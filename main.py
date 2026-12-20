from datetime import datetime
import os
from pathlib import Path
import re
import subprocess
import sys
import warnings

warnings.filterwarnings("ignore")

TICKER_RE = re.compile(r"^[A-Z0-9][A-Z0-9.\-]{0,9}$")


def _configure_env():
    from utils import get_openai_api_key, get_serper_api_key

    openai_api_key = get_openai_api_key()
    if openai_api_key:
        os.environ["OPENAI_API_KEY"] = openai_api_key
    os.environ["OPENAI_MODEL_NAME"] = "gpt-4o-mini"

    serper_api_key = get_serper_api_key()
    if serper_api_key:
        os.environ["SERPER_API_KEY"] = serper_api_key


def _initial_stocks():
    from utils import PORTFOLIO, PRESET_STOCKS

    default = {s["ticker"] for s in PORTFOLIO}
    stocks = [dict(s, selected=s["ticker"] in default) for s in PRESET_STOCKS]
    have = {s["ticker"] for s in stocks}
    stocks += [dict(s, selected=True) for s in PORTFOLIO if s["ticker"] not in have]
    return stocks


def run_streamlit_app(verbose: bool = True):
    import streamlit as st

    from crew.agents import build_agents
    from crew.tasks import run_portfolio_crews
    from email_service import email_configured, send_report_email
    from report import build_pdf, now_label, render_briefing
    from utils import (
        EMAIL_RECIPIENT,
        YF_AVAILABLE,
        get_history,
        market_snapshot,
        price_signals,
    )

    _configure_env()
    st.set_page_config(page_title="Daily Portfolio Briefing", layout="wide")
    st.title("Daily portfolio briefing")
    st.caption("Choose the stocks to analyse, add or remove tickers, then click Submit.")

    if "stocks_state" not in st.session_state:
        st.session_state.stocks_state = _initial_stocks()

    # Portfolio controls
    for idx, s in enumerate(list(st.session_state.stocks_state)):
        col_cb, col_bench, col_rm = st.columns([5, 2, 1])
        with col_cb:
            checked = st.checkbox(
                f'{s["ticker"]} - {s["company"]}',
                value=s.get("selected", True),
                key=f'sel_{s["ticker"]}_{idx}',
            )
            s["selected"] = checked
        with col_bench:
            st.caption(f'benchmark {s.get("benchmark") or "SPY"}')
        with col_rm:
            if st.button("✕", key=f'rm_{s["ticker"]}_{idx}', help=f'Remove {s["ticker"]}'):
                st.session_state.stocks_state.pop(idx)
                st.rerun()

    # Add / reset form
    c1, c2, c3, c4, c5 = st.columns([2, 3, 2, 1.5, 1.5])
    with c1:
        ticker_in = st.text_input("Ticker", placeholder="e.g. TSLA", label_visibility="collapsed")
    with c2:
        company_in = st.text_input("Company (optional)", placeholder="Company (optional)", label_visibility="collapsed")
    with c3:
        bench_in = st.text_input("Benchmark", placeholder="Benchmark (default SPY)", label_visibility="collapsed")
    with c4:
        add_clicked = st.button("Add stock", use_container_width=True)
    with c5:
        reset_clicked = st.button("Reset list", use_container_width=True)

    if add_clicked:
        t = ticker_in.strip().upper()
        if not TICKER_RE.match(t):
            st.warning("Enter a ticker such as TSLA or BRK-B.")
        elif any(x["ticker"] == t for x in st.session_state.stocks_state):
            st.warning(f"{t} is already in the list.")
        else:
            st.session_state.stocks_state.append({
                "ticker": t,
                "company": company_in.strip() or t,
                "benchmark": bench_in.strip().upper() or "SPY",
                "selected": True,
            })
            if YF_AVAILABLE and get_history(t, "5d") is None:
                st.warning(f"Added {t}, but no price data was found; it will be analysed from news only.")
            else:
                st.success(f"Added {t}.")
            st.rerun()

    if reset_clicked:
        st.session_state.stocks_state = _initial_stocks()
        st.info("List reset.")
        st.rerun()

    cfg_ok = email_configured()
    send_email = st.checkbox(
        f"Email the PDF to {EMAIL_RECIPIENT}" if cfg_ok else "Email the PDF (not configured: see .env settings)",
        value=cfg_ok,
        disabled=not cfg_ok,
    )
    show_logs = st.checkbox("Show agent logs in terminal", value=verbose)

    if st.button("Submit", type="primary"):
        chosen = [
            {k: v for k, v in s.items() if k != "selected"}
            for s in st.session_state.stocks_state
            if s.get("selected")
        ]
        if not chosen:
            st.warning("Tick at least one stock.")
            return

        progress_bar = st.progress(0.0)
        status_box = st.empty()

        def on_progress(done: int, total: int, msg: str):
            progress_bar.progress(min(max(done / max(total, 1), 0.0), 1.0))
            status_box.info(msg)

        try:
            on_progress(0, len(chosen) + 1, "Fetching market and price data...")
            market = market_snapshot()
            signals = {
                s["ticker"]: price_signals(s["ticker"], s.get("benchmark") or "SPY")
                for s in chosen
            }

            agents = build_agents(verbose=show_logs)
            market_summary, stock_reports = run_portfolio_crews(
                market=market,
                signals=signals,
                agents=agents,
                verbose=show_logs,
                portfolio=chosen,
                on_progress=on_progress,
            )

            status_box.info("Building the report and PDF...")
            stamp = now_label()
            html_report = render_briefing(market, market_summary, stock_reports, stamp=stamp)
            pdf_bytes = build_pdf(market, market_summary, stock_reports, stamp=stamp)
            fname = f"portfolio_briefing_{datetime.now().strftime('%Y-%m-%d_%H%M')}.pdf"
            Path(fname).write_bytes(pdf_bytes)

            st.download_button(
                "Download PDF",
                data=pdf_bytes,
                file_name=fname,
                mime="application/pdf",
            )
            st.components.v1.html(html_report, height=1100, scrolling=True)

            if send_email:
                status_box.info("Sending email...")
                ok, msg = send_report_email(pdf_bytes, fname, stock_reports, market_summary)
                (st.success if ok else st.warning)(f"Report ready. {msg}")
            else:
                st.success("Report ready.")
            progress_bar.progress(1.0)
        except Exception as e:
            st.error(f"Something went wrong: {type(e).__name__}: {e}")


def main():
    if "--ui" in sys.argv:
        run_streamlit_app(verbose=True)
        return

    cmd = [sys.executable, "-m", "streamlit", "run", str(Path(__file__).resolve()), "--", "--ui"]
    raise SystemExit(subprocess.call(cmd))


if __name__ == "__main__":
    main()
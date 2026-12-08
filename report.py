from datetime import datetime
import html
from pathlib import Path

from utils import FLAT_THRESHOLD_PCT, RISK_TOLERANCE, TIME_HORIZON, TIMEZONE

GREEN, RED, AMBER = "#4ade80", "#f87171", "#fbbf24"
TAG_STYLES = {
    "Potential positive catalyst": ("#4ade80", "#12301d"),
    "Potential negative catalyst": ("#f97316", "#3a1a0c"),
    "Broader market factor":       ("#fbbf24", "#3a2e0c"),
    "Informational":               ("#a1a1aa", "#27272a"),
}
REC_STYLES = {"BUY NOW": GREEN, "SELL NOW": RED, "WAIT": AMBER}

CSS = """
<style>
.brief{font-family:'Segoe UI',system-ui,-apple-system,sans-serif;color:#f4f4f5;max-width:860px}
.brief .card{background:#000;border:1px solid #2a2a2a;border-radius:16px;padding:22px 24px;margin:0 0 20px}
.brief h2{font-size:20px;margin:0 0 14px;color:#f4f4f5}
.brief h3{font-size:17px;margin:0;color:#f4f4f5}
.brief .muted{color:#a1a1aa;font-size:13px}
.brief .row{display:flex;justify-content:space-between;align-items:baseline;gap:12px}
.brief .big{font-size:26px;font-weight:600}
.brief hr{border:0;border-top:1px solid #222;margin:18px 0}
.brief .idx{display:flex;flex-wrap:wrap;gap:10px;margin:12px 0}
.brief .tile{border:1px solid #2a2a2a;border-radius:10px;padding:8px 12px;min-width:150px}
.brief .dev{display:grid;grid-template-columns:28px 1fr;margin-bottom:16px}
.brief .num{color:#d4d4d8;font-size:16px}
.brief .devbody{border-left:2px solid #333;padding-left:12px}
.brief .dev:last-child .devbody{border-left-color:transparent}
.brief .devtitle{font-weight:600;font-size:16px}
.brief .pill{display:inline-block;border-radius:999px;padding:3px 12px;font-size:13px;margin-top:8px}
.brief a{color:#93c5fd}
.brief .rec{border-radius:999px;padding:6px 16px;font-weight:700;font-size:15px;border:2px solid}
.brief .cols{display:grid;grid-template-columns:1fr 1fr;gap:18px}
.brief ul{margin:6px 0 0;padding-left:18px;line-height:1.5}
.brief p{line-height:1.55;margin:6px 0}
@media (max-width:640px){.brief .cols{grid-template-columns:1fr}}
</style>
"""

e = lambda s: html.escape(str(s if s is not None else ""))


def move_color(change, flat=FLAT_THRESHOLD_PCT):
    if change is None:
        return "#a1a1aa"
    return GREEN if change > flat else RED if change < -flat else AMBER


def render_market(snapshot, summary):
    main = next((r for r in snapshot if r["symbol"] == "^GSPC" and r["available"]), None)
    if main:
        c = main["change_pct"]
        label = (
            "Better than the previous session" if c > FLAT_THRESHOLD_PCT else
            "Worse than the previous session" if c < -FLAT_THRESHOLD_PCT else
            "Roughly flat vs. the previous session"
        )
        head = (
            f'<span class="big" style="color:{move_color(c)}">&#9679; {label}</span>'
            f'<span class="muted">S&amp;P 500, as of {e(main["as_of"])}</span>'
        )
    else:
        head = '<span class="muted">Index data unavailable today.</span>'
    tiles = ""
    for r in snapshot:
        if not r["available"]:
            tiles += f'<div class="tile"><div class="muted">{e(r["name"])}</div>n/a</div>'
            continue
        c = r["change_pct"]
        # A rising VIX means more fear, so its colours are inverted
        col = move_color(-c if r["symbol"] == "^VIX" else c)
        tiles += (
            f'<div class="tile"><div class="muted">{e(r["name"])}</div>'
            f'{r["close"]:,} <b style="color:{col}">{c:+.2f}%</b></div>'
        )
    return (
        f'<div class="card"><h2>Current market conditions</h2>'
        f'<div class="row">{head}</div><div class="idx">{tiles}</div>'
        f'<p>{e(summary)}</p></div>'
    )


def render_stock(item):
    stock, sig, rep = item["stock"], item["signals"], item["report"]
    title = f'Research output: {e(stock["company"])} ({e(stock["ticker"])})'
    if rep is None:
        return (
            f'<div class="card"><h2>{title}</h2><p class="muted">The analyst '
            f'did not return valid JSON. Raw output:</p><pre style="white-space:'
            f'pre-wrap">{e(item["raw"])}</pre></div>'
        )

    if sig.get("available"):
        c = sig["change_1d_pct"]
        bench = ""
        if "benchmark_change_1d_pct" in sig:
            bench = (
                f' Sector benchmark {e(sig["benchmark"])}: '
                f'{sig["benchmark_change_1d_pct"]:+.2f}%.'
            )
        move = (
            f'<div class="row" style="margin-bottom: 12px;">'
            f'<h3>Daily stock movement</h3>'
            f'<span class="big" style="color:{move_color(c)}">{c:+.2f}%</span>'
            f'</div>'
            f'<div class="muted">'
            f'Close {sig["last_close"]:,} on {e(sig["as_of"])}. '
            f'<span style="margin-left: 1.5em;">{e(sig["trend"])}.{bench}</span>'
            f'</div>'
        )
    else:
        move = '<h3>Daily stock movement</h3><div class="muted">Price data unavailable.</div>'

    devs = ""
    for i, d in enumerate(rep.get("developments", []), 1):
        fg, bg = TAG_STYLES.get(d.get("tag"), TAG_STYLES["Informational"])
        link = (
            f' <a href="{e(d.get("url"))}" target="_blank">{e(d.get("source") or "source")}</a>'
            if d.get("url") else ""
        )
        devs += (
            f'<div class="dev"><div class="num">{i}</div><div class="devbody">'
            f'<div class="devtitle">{e(d.get("title"))}</div>'
            f'<p>{e(d.get("summary"))}</p>'
            f'<div class="muted">{e(d.get("published"))}{link}</div>'
            f'<span class="pill" style="color:{fg};background:{bg}">{e(d.get("tag"))}</span>'
            f'</div></div>'
        )
    if not devs:
        devs = '<p class="muted">No distinct news found in the last 24 hours.</p>'

    rec = rep.get("recommendation", "WAIT")
    rc = REC_STYLES.get(rec, AMBER)
    bullets = lambda xs: "".join(f"<li>{e(x)}</li>" for x in (xs or []))

    return f"""
<div class="card">
  <h2>{title}</h2>
  {move}
  <hr><h3 style="margin-bottom:14px">Potential contributing developments</h3>
  {devs}
  <hr>
  <div class="row"><h3>Recommendation</h3>
    <span class="rec" style="color:{rc};border-color:{rc}">{e(rec)}</span></div>
  <p>{e(rep.get("verdict"))}</p>
  <div class="muted">Confidence: {e(rep.get("confidence"))}. Risk tolerance: {e(RISK_TOLERANCE)}.
    Horizon: {e(TIME_HORIZON)}.</div>
  <div class="cols" style="margin-top:14px">
    <div><b style="color:{GREEN}">Key investing reasons</b><ul>{bullets(rep.get("key_investing_reasons"))}</ul></div>
    <div><b style="color:{RED}">Key risks</b><ul>{bullets(rep.get("key_risks"))}</ul></div>
  </div>
  <p style="margin-top:12px"><b>Price signals:</b> {e(rep.get("price_signal_read"))}</p>
  <hr><h3>Research conclusion</h3>
  <p>{e(rep.get("research_conclusion"))}</p>
</div>"""


def render_briefing(snapshot, summary, reports):
    stamp = datetime.now().strftime("%d %b %Y, %H:%M")
    body = render_market(snapshot, summary) + "".join(render_stock(r) for r in reports)
    footer = (
        '<p class="muted">Generated by an AI research crew from public news '
        'and market data. Not financial advice; verify before acting.</p>'
    )
    return (
        f'{CSS}<div class="brief"><p class="muted">Daily portfolio briefing, '
        f'{stamp} ({e(TIMEZONE)} config)</p>{body}{footer}</div>'
    )


def save_html_report(html_content: str, output_path: str | Path = "briefing.html") -> Path:
    path = Path(output_path)
    path.write_text(html_content, encoding="utf-8")
    return path
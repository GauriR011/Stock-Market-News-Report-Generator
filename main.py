import os
import warnings

warnings.filterwarnings("ignore")

from crew.agents import build_agents
from crew.tasks import run_portfolio_crews
from report import render_briefing, save_html_report
from utils import (
    PORTFOLIO,
    get_openai_api_key,
    get_serper_api_key,
    market_snapshot,
    price_signals,
)

VERBOSE = True  # set to False to hide the agents' step-by-step logs


def main():
    openai_api_key = get_openai_api_key()
    if openai_api_key:
        os.environ["OPENAI_API_KEY"] = openai_api_key
    os.environ["OPENAI_MODEL_NAME"] = "gpt-4o-mini"

    serper_api_key = get_serper_api_key()
    if serper_api_key:
        os.environ["SERPER_API_KEY"] = serper_api_key

    market = market_snapshot()
    signals = {
        s["ticker"]: price_signals(s["ticker"], s.get("benchmark", "SPY"))
        for s in PORTFOLIO
    }

    agents = build_agents(verbose=VERBOSE)
    market_summary, stock_reports = run_portfolio_crews(
        market=market,
        signals=signals,
        agents=agents,
        verbose=VERBOSE,
        portfolio=PORTFOLIO,
    )

    html_report = render_briefing(market, market_summary, stock_reports)
    out_file = save_html_report(html_report, "briefing.html")
    print(f"\nBriefing saved to {out_file.resolve()}")


if __name__ == "__main__":
    main()
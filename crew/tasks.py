import json
import re
from pathlib import Path
import yaml
from crewai import Task, Crew, Process

from utils import (
    PORTFOLIO,
    RISK_TOLERANCE,
    TIME_HORIZON,
    MAX_NEWS_PER_STOCK,
    NEWS_LOOKBACK_HOURS,
)

TASKS_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "tasks.yaml"

REPORT_FORMAT_SPEC = """Return ONLY a JSON object (no markdown fences, no commentary) with these keys:
{
  "recommendation": "BUY NOW" | "SELL NOW" | "WAIT",
  "confidence": "Low" | "Medium" | "High",
  "verdict": "one sentence explaining the call",
  "developments": [
    {
      "title": "2-4 word heading, e.g. Earnings outlook",
      "summary": "one sentence describing what happened",
      "tag": "Potential positive catalyst" | "Potential negative catalyst" | "Broader market factor" | "Informational",
      "source": "publisher name",
      "url": "article link",
      "published": "publish time as given"
    }
  ],
  "key_investing_reasons": ["2-4 short points"],
  "key_risks": ["2-4 short points"],
  "price_signal_read": "1-2 sentences interpreting the price signals",
  "research_conclusion": "2-3 sentences"
}"""


def load_tasks_config(config_path: Path = TASKS_CONFIG_PATH) -> dict:
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def output_text(result) -> str:
    # Old CrewAI returns a string; newer versions return a CrewOutput with .raw
    return str(getattr(result, "raw", result))


def parse_json(text):
    text = re.sub(r"```(?:json)?", "", str(text))
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        return None
    try:
        return json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return None


def build_market_task(snapshot, market_analyst, tasks_config: dict) -> Task:
    cfg = tasks_config["market_task"]
    return Task(
        description=cfg["description"].format(
            snapshot_json=json.dumps(snapshot, indent=2)
        ),
        expected_output=cfg["expected_output"].strip(),
        agent=market_analyst,
    )


def build_stock_tasks(stock, sig, agents: dict, tasks_config: dict) -> list[Task]:
    name, ticker = stock["company"], stock["ticker"]
    n = MAX_NEWS_PER_STOCK

    res_cfg = tasks_config["stock_research_task"]
    research = Task(
        description=res_cfg["description"].format(
            max_news=n,
            company=name,
            ticker=ticker,
            lookback_hours=NEWS_LOOKBACK_HOURS,
        ),
        expected_output=res_cfg["expected_output"].format(max_news=n).strip(),
        agent=agents["news_researcher"],
    )

    sum_cfg = tasks_config["stock_summarize_task"]
    summarize = Task(
        description=sum_cfg["description"].format(
            company=name,
            ticker=ticker,
        ),
        expected_output=sum_cfg["expected_output"].strip(),
        agent=agents["news_summarizer"],
        context=[research],
    )

    price_block = (
        json.dumps(sig, indent=2)
        if sig.get("available")
        else "Price data is unavailable today."
    )
    rep_cfg = tasks_config["stock_report_task"]
    report = Task(
        description=rep_cfg["description"].format(
            company=name,
            ticker=ticker,
            risk_tolerance=RISK_TOLERANCE,
            time_horizon=TIME_HORIZON,
            price_block=price_block,
            report_format_spec=REPORT_FORMAT_SPEC,
        ),
        expected_output=rep_cfg["expected_output"].strip(),
        agent=agents["investment_analyst"],
        context=[research, summarize],
    )
    return [research, summarize, report]



def run_portfolio_crews(
    market,
    signals,
    agents: dict,
    verbose: bool = True,
    portfolio=None,
    tasks_config: dict | None = None,
    on_progress=None,
):
    if portfolio is None:
        portfolio = PORTFOLIO
    if tasks_config is None:
        tasks_config = load_tasks_config()
    if on_progress is None:
        on_progress = lambda done, total, msg: None

    total = len(portfolio) + 1
    on_progress(0, total, "Market Conditions Analyst is writing the summary...")

    market_crew = Crew(
        agents=[agents["market_analyst"]],
        tasks=[build_market_task(market, agents["market_analyst"], tasks_config)],
        process=Process.sequential,
        verbose=verbose,
    )
    market_summary = output_text(market_crew.kickoff())
    on_progress(1, total, "Market summary done.")

    stock_reports = []
    for i, stock in enumerate(portfolio, 1):
        ticker = stock["ticker"]
        on_progress(i, total, f"Researching {ticker} ({i} of {len(portfolio)})...")
        print(f"\n===== Researching {ticker} =====\n")
        crew = Crew(
            agents=[
                agents["news_researcher"],
                agents["news_summarizer"],
                agents["investment_analyst"],
            ],
            tasks=build_stock_tasks(stock, signals[ticker], agents, tasks_config),
            process=Process.sequential,
            verbose=verbose,
        )
        raw = output_text(crew.kickoff())
        stock_reports.append({
            "stock": stock,
            "signals": signals[ticker],
            "report": parse_json(raw),
            "raw": raw,
        })
        on_progress(i + 1, total, f"{ticker} done.")

    return market_summary, stock_reports
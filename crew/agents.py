from pathlib import Path
import yaml
from crewai import Agent

from tools.financial_tools import recent_news_search, scrape_tool

AGENTS_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "agents.yaml"


def load_agents_config(config_path: Path = AGENTS_CONFIG_PATH) -> dict:
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def build_market_analyst(config: dict, verbose: bool = True) -> Agent:
    cfg = config["market_analyst"]
    return Agent(
        role=cfg["role"].strip(),
        goal=cfg["goal"].strip(),
        backstory=cfg["backstory"].strip(),
        tools=[recent_news_search],
        allow_delegation=cfg.get("allow_delegation", False),
        max_iter=3,
        verbose=verbose,
    )


def build_news_researcher(config: dict, verbose: bool = True) -> Agent:
    cfg = config["news_researcher"]
    return Agent(
        role=cfg["role"].strip(),
        goal=cfg["goal"].strip(),
        backstory=cfg["backstory"].strip(),
        tools=[recent_news_search, scrape_tool],
        allow_delegation=cfg.get("allow_delegation", False),
        max_iter=5,
        verbose=verbose,
    )


def build_news_summarizer(config: dict, verbose: bool = True) -> Agent:
    cfg = config["news_summarizer"]
    return Agent(
        role=cfg["role"].strip(),
        goal=cfg["goal"].strip(),
        backstory=cfg["backstory"].strip(),
        allow_delegation=cfg.get("allow_delegation", False),
        verbose=verbose,
    )


def build_investment_analyst(config: dict, verbose: bool = True) -> Agent:
    cfg = config["investment_analyst"]
    return Agent(
        role=cfg["role"].strip(),
        goal=cfg["goal"].strip(),
        backstory=cfg["backstory"].strip(),
        allow_delegation=cfg.get("allow_delegation", False),
        verbose=verbose,
    )


def build_agents(verbose: bool = True, config_path: Path = AGENTS_CONFIG_PATH) -> dict:
    config = load_agents_config(config_path)
    return {
        "market_analyst": build_market_analyst(config, verbose=verbose),
        "news_researcher": build_news_researcher(config, verbose=verbose),
        "news_summarizer": build_news_summarizer(config, verbose=verbose),
        "investment_analyst": build_investment_analyst(config, verbose=verbose),
    }
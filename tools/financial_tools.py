import os
import requests

try:
    from crewai_tools import tool, ScrapeWebsiteTool
except ImportError:  # newer CrewAI versions
    from crewai.tools import tool
    from crewai_tools import ScrapeWebsiteTool

from utils import NEWS_LOOKBACK_HOURS

scrape_tool = ScrapeWebsiteTool()

# Reuse the same proxy base URL as SerperDevTool
SERPER_BASE_URL = os.getenv(
    "DLAI_SERPER_BASE_URL",
    "https://google.serper.dev"
).rstrip("/")

NEWS_URL = f"{SERPER_BASE_URL}/news"

TIME_FILTER = (
    "qdr:d"
    if NEWS_LOOKBACK_HOURS == 24
    else f"qdr:h{NEWS_LOOKBACK_HOURS}"
)


@tool("Recent News Search")
def recent_news_search(query: str) -> str:
    """
    Searches Google News for articles within the specified time window.
    Returns title, source, publication time, link and snippet.
    """
    api_key = os.environ.get("SERPER_API_KEY")

    if not api_key:
        return "ERROR: Serper API key is missing."

    try:
        response = requests.post(
            NEWS_URL,
            headers={
                "X-API-KEY": api_key,
                "Content-Type": "application/json"
            },
            json={
                "q": query,
                "tbs": TIME_FILTER,
                "num": 10
            },
            timeout=20
        )

        if response.status_code != 200:
            return (
                f"Serper News API Error: {response.status_code}\n"
                f"{response.text[:1000]}"
            )

        items = response.json().get("news", [])

    except Exception as e:
        return f"News search failed: {type(e).__name__}: {e}"

    if not items:
        return "No articles found in the requested time window."

    lines = []

    for i, item in enumerate(items, 1):
        lines.append(
            f"{i}. {item.get('title', '')}\n"
            f"   Source: {item.get('source', '?')}\n"
            f"   Published: {item.get('date', '?')}\n"
            f"   Link: {item.get('link', '')}\n"
            f"   Snippet: {item.get('snippet', '')[:300]}"
        )

    return "\n".join(lines)
# Daily Portfolio Briefing: Multi-agent Financial Analysis

Financial analysis pipeline built with CrewAI, Serper news search, `ScrapeWebsiteTool`, and `yfinance`.

## Structure

```text
financial_analysis/
├── config/
│   ├── agents.yaml
│   └── tasks.yaml
├── crew/
│   ├── __init__.py
│   ├── agents.py
│   └── tasks.py
├── tools/
│   ├── __init__.py
│   └── financial_tools.py
├── utils.py
├── main.py
├── report.py
├── requirements.txt
└── README.md
```

- `config/agents.yaml` & `config/tasks.yaml`: Agent personas and task prompt templates.
- `crew/agents.py` & `crew/tasks.py`: CrewAI `Agent`, `Task`, and `Crew` orchestration.
- `tools/financial_tools.py`: `recent_news_search` tool and initialized `scrape_tool = ScrapeWebsiteTool()`.
- `utils.py`: Environment/API helpers, portfolio/market configuration, and price/signal calculations.
- `report.py`: HTML briefing renderer and file exporter.
- `main.py`: CLI entry point.

## Setup & Run

1. Create a `.env` file with `OPENAI_API_KEY` and `SERPER_API_KEY` following the format: **API_KEYNAME=NoSpacesOrQuotesString**
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Run the pipeline
    ```bash
    python main.py
    ```


## To do:

- Create a proper README file -> Project overview, Tools and Tech, Agent summary and squential workflow, Result Snapshots
- Prompt optimization
- Convert generated report to pdf
- Email report
- Schedule time to email
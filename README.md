# Daily Portfolio Briefing: Multi-Agent Financial Analysis

<p align= center>
    <img width="650" height="360" alt="Stocks_Thumbnail" src="https://github.com/user-attachments/assets/356f348f-89f1-469a-84f0-4ae23cb5ee3e" />
</p>

<br>

An automated, multi-agent AI system built with **CrewAI** that generates personalized daily stock market briefings from portfolio holdings. It combines real-time market data, recent financial news, and your investor profile to deliver a  PDF report, and an automated email summary.

<br>

> **Disclaimer:** This is a research tool, not financial advice. Always verify information before making investment decisions.

<br>

## Project Overview

#### Multi-agent pipeline 

Uses a four-agent sequential CrewAI workflow to analyze market conditions, research distinct stock news from the past 24 hours, summarize each story with likely impact, and produce a disciplined **BUY NOW / SELL NOW / WAIT** recommendation.

#### Deterministic price signals: 

Computes index moves, moving averages (SMA-50 / SMA-200), volatility, and sector-relative performance directly in Python (`yfinance`) so numerical figures are never hallucinated by an LLM.

#### Interactive web UI & delivery

Runs locally via a **Streamlit** interface (launched from `main.py`) where you can add, remove, and select portfolio tickers, preview the briefing, download the **ReportLab** PDF, and automatically email the report via Gmail SMTP.

<br>

## Tools & Tech Stack

- **Orchestration:** CrewAI, CrewAI Tools
- **LLM & Search:** OpenAI (`gpt-4o-mini`), Serper News API, `ScrapeWebsiteTool`
- **Market Data:** `yfinance`
- **Interface:** Streamlit (local web app) & `ipywidgets` (Jupyter notebook)
- **Reporting & Delivery:** ReportLab (PDF generation), HTML/CSS, Python `smtplib` (Gmail SMTP)
- **Configuration:** `python-dotenv`, PyYAML

<br>

## Agent Summary & Sequential Workflow

```text
Market Snapshot (yfinance)
        
        ▼
        
[1. Market Conditions Analyst]  Summarizes overall US index performance & session drivers
        
        ▼
        
  For each selected stock:
[2. Financial News Researcher]  Finds up to 3 distinct news stories (last 24 hours)
        
        ▼
        
[3. Financial News Summarizer]  Condenses stories & tags impact (company vs. macro)
        
        ▼
        
[4. Investment Analyst]         Weighs news + price signals + investor profile
                                Outputs structured JSON (BUY NOW / SELL NOW / WAIT)
        ▼
        
HTML Preview + ReportLab PDF + Gmail Email Delivery

```

| **Agent** | **Role** | **Tools** |
|---|---|---|
| **Market Conditions Analyst** | Writes a brief, factual opening summary of the last US equity session using exact index figures. | `recent_news_search` |
| **Financial News Researcher** | Retrieves the top distinct news stories per ticker, filtering out duplicate coverage and spam. | `recent_news_search`, `ScrapeWebsiteTool` |
| **Financial News Summarizer** | Distills each story into a short heading, one-sentence summary, and impact tag using cautious language. | — |
| **Investment Analyst** | Combines news, technical price signals, risk tolerance, and time horizon to issue a final JSON recommendation. | — |

<br>

## Project Structure
```text
financial_analysis/
├── config/
│   ├── agents.yaml            # Agent role, goal, and backstory definitions
│   └── tasks.yaml             # Task prompt templates
├── crew/
│   ├── __init__.py
│   ├── agents.py              # CrewAI Agent builders
│   └── tasks.py               # Task builders & Crew orchestration
├── tools/
│   ├── __init__.py
│   └── financial_tools.py     # Custom Serper news search & ScrapeWebsiteTool
├── utils.py                   # Env helpers, portfolio/market config, price signals
├── email_service.py           # Gmail SMTP email builder and sender
├── report.py                  # HTML briefing renderer & ReportLab PDF generator
├── main.py                    # Streamlit UI entry point
├── Financial_analysis.ipynb   # Notebook version (ipywidgets UI)
├── requirements.txt           # Python dependencies
└── README.md
```

<br>

## User Interface & Workflow

#### 1. Portfolio Selection
Add stocks (with optional company name and benchmark ETF), remove stocks, or reset the preset list. Use the checkboxes to choose which stocks to analyze for the day, then click Submit.

<!-- <video controls src="https://github.com/user-attachments/assets/12492ed6-ee9f-40aa-aa59-d7999b954503" title="Portfolio Selection"></video> -->
https://github.com/user-attachments/assets/12492ed6-ee9f-40aa-aa59-d7999b954503

#### 2. Report Preview, PDF Download & Email Delivery
Once the crew finishes running, an HTML preview of the full briefing appears directly in the interface. Use the Download PDF button to save the print-friendly report locally. If email is configured and checked, the summary and PDF attachment are automatically emailed to all configured recipients.

<!-- <video controls src="https://github.com/user-attachments/assets/15d33f07-4b8d-43b0-9c7c-6a1b9392fd9c" title="Report Preview"></video> -->
https://github.com/user-attachments/assets/15d33f07-4b8d-43b0-9c7c-6a1b9392fd9c

<!-- <video controls src="https://github.com/user-attachments/assets/1f4b4744-7ba6-4c8f-9b2d-3bbe46c5a784" title="Email Delivery"></video> -->
https://github.com/user-attachments/assets/1f4b4744-7ba6-4c8f-9b2d-3bbe46c5a784


<br>

## Setup & Run
1. Configure Environment Variables
   
    Create a .env file in the project root using the format KEY=value (no spaces or quotes around values):
    
    ```text
    OPENAI_API_KEY=your_openai_api_key
    SERPER_API_KEY=your_serper_api_key
    
    # Optional: Gmail delivery (requires 2-Step Verification + Google App Password)
    EMAIL_SENDER=your_email@gmail.com
    GMAIL_APP_PASSWORD=your_16_char_app_password
    EMAIL_RECIPIENT=recipient@example.com
    ```


2. Install Dependencies
    ```bash
    pip install -r requirements.txt
    ```

3. Run the Application

    ####   Option A: Streamlit Web App
    
    ```bash
    python main.py
    ```
    
   ####    Option B: Jupyter Notebook

   Open Financial_analysis.ipynb (with .env in the same folder) and run all cells.

<br>

## TO DO

> Prompt optimization

> Add guardrails (stock/ticker verification before crew execution and output credibility checks)



<!--
RUN THIS IN JUPYTER NB CELL AFTER UPLOADING ALL THE MODULAR FILES

from datetime import datetime
from pathlib import Path
from app import _configure_env, _initial_stocks  # Replace 'app' with your filename
from crew.agents import build_agents
from crew.tasks import run_portfolio_crews
from email_service import email_configured, send_report_email
from report import build_pdf, now_label, render_briefing
from utils import market_snapshot, price_signals

# 1. Load API keys from DeepLearning.AI's utils
_configure_env()

# 2. Pick stocks (uses your default selected portfolio)
chosen = [
    {k: v for k, v in s.items() if k != "selected"}
    for s in _initial_stocks()
    if s.get("selected")
]

# 3. Fetch market data & run CrewAI agents
market = market_snapshot()
signals = {
    s["ticker"]: price_signals(s["ticker"], s.get("benchmark") or "SPY")
    for s in chosen
}

agents = build_agents(verbose=True)
market_summary, stock_reports = run_portfolio_crews(
    market=market,
    signals=signals,
    agents=agents,
    verbose=True,
    portfolio=chosen,
)

# 4. Generate PDF & display HTML preview right inside Jupyter!
stamp = now_label()
html_report = render_briefing(market, market_summary, stock_reports, stamp=stamp)
pdf_bytes = build_pdf(market, market_summary, stock_reports, stamp=stamp)

fname = f"portfolio_briefing_{datetime.now().strftime('%Y-%m-%d_%H%M')}.pdf"
Path(fname).write_bytes(pdf_bytes)
print(f"Saved {fname}")

# Render the report inline in the notebook
from IPython.display import HTML, display
display(HTML(html_report))

# 5. Optional: Send email if .env is configured
if email_configured():
    ok, msg = send_report_email(pdf_bytes, fname, stock_reports, market_summary)
    print(msg)

-->


        
 

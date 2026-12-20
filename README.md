# Daily Portfolio Briefing: Multi-agent Financial Analysis

## Project Overview
-	Developed a multi-agent AI system using CrewAI to automate the generation of personalised stock market news reports based on portfolio holdings.
-	Designed a four-agent workflow comprising Market Analyst, News Researcher, Summarizer and Investment Analyst agents to analyzer the market, retrieve the relavent stocks news, summarise it, and generate a investment recommendation using the news, price signals, and the investor's profile.
-	Automated report generation, producing structured newsletters containing relevant headlines and article summaries and delivering them via email.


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
├── email_serice.py
├── report.py
├── requirements.txt
└── README.md
```

- `config/agents.yaml` & `config/tasks.yaml`: Agent personas and task prompt templates.
- `crew/agents.py` & `crew/tasks.py`: CrewAI `Agent`, `Task`, and `Crew` orchestration.
- `tools/financial_tools.py`: defined news search and scraping tools
- `utils.py`: Environment/API helpers, portfolio/market configuration, and price/signal calculations.
- `email_serice.py`: Emails the recipient email IDs that are mentioned in `.env` file
- `report.py`: HTML briefing renderer
- `main.py`: CLI / user interface entry point


## User Interface and Project Workflow
Here is a video of how the user interface looks. Here, the users can add or remove stocks from their portfolio. The checkboxes next to the stocks are for the user to choose which stocks they want the news extracted for the day and click Submit once they finalize the stocks. 


Here is a video that shows how the report looks once the crew is done running. As you can see, there is a preview of the report on the interface itself. There is a download button that allows you to download the PDF version of this report onto the device that you're using. Moreover, once the crew is done running, a PDF report and summary are automatically emailed to the provided recipient email addresses. 


## Setup & Run

There are two ways to run the code:
1. By running the Jupyter notebook file
    1. Create a `.env` file with `OPENAI_API_KEY` and `SERPER_API_KEY` following the format: **API_KEYNAME=NoSpacesOrQuotesString**
    2. Save the `.env` file in the same directory/folder as the Jupyter Notebook file
    3. Run all cells of the notebook.
       
2. Running the project through the terminal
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
- Add guardrails (stock verification before sending to the crew, verifying output credibility)

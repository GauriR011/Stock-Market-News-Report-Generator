import os
from dotenv import load_dotenv, find_dotenv
                                                                                                                # the format for that file is (without the comment)                                                                                                                                       #API_KEYNAME=AStringThatIsTheLongAPIKeyFromSomeService
def load_env():
    _ = load_dotenv(find_dotenv())

def get_openai_api_key():
    load_env()
    openai_api_key = os.getenv("OPENAI_API_KEY")
    return openai_api_key

def get_serper_api_key():
    load_env()
    openai_api_key = os.getenv("SERPER_API_KEY")
    return openai_api_key


# break line every 80 characters if line is longer than 80 characters
# don't break in the middle of a word
def pretty_print_result(result):
  parsed_result = []
  for line in result.split('\n'):
      if len(line) > 80:
          words = line.split(' ')
          new_line = ''
          for word in words:
              if len(new_line) + len(word) + 1 > 80:
                  parsed_result.append(new_line)
                  new_line = word
              else:
                  if new_line == '':
                      new_line = word
                  else:
                      new_line += ' ' + word
          parsed_result.append(new_line)
      else:
          parsed_result.append(line)
  return "\n".join(parsed_result)



# Portfolio
# "benchmark" is the sector ETF each stock's daily move is compared against,
# so the report can tell a stock-specific move from a sector-wide one.
PORTFOLIO = [
    {"ticker": "AAPL", "company": "Apple", "benchmark": "XLK"},
#     {"ticker": "NVDA", "company": "NVIDIA", "benchmark": "SMH"},
#     {"ticker": "MSFT", "company": "Microsoft", "benchmark": "XLK"}
]

# Market indices used for the "Current Market Conditions" banner
MARKET_INDICES = {
    "^GSPC": "S&P 500",
    "^IXIC": "Nasdaq Composite",
    "^DJI": "Dow Jones",
    "^VIX": "VIX (volatility)",
}
# A move smaller than this (in %) is shown as "flat" (amber) instead of green/red
FLAT_THRESHOLD_PCT = 0.25

# Investor profile (used by the recommendation agent)
RISK_TOLERANCE = "Medium"                  # "Low", "Medium" or "High"
TIME_HORIZON = "Medium term (6-12 months)" # e.g. "Short term (under 1 month)", "Long term (3+ years)"

# Scheduling
REPORT_TIME = "08:00"
TIMEZONE = "Asia/Dubai"

# Report configuration
REPORT_FORMAT = "pdf_html"

# Email configuration
# EMAIL_RECIPIENT = os.getenv("EMAIL_RECIPIENT")
EMAIL_RECIPIENT = ...

# News configuration
MAX_NEWS_PER_STOCK = 3
NEWS_LOOKBACK_HOURS = 24
import os
import math
from dotenv import load_dotenv, find_dotenv
                                                                                                                                     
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


# ----------------------------------------------------------------------

# Stocks offered in the interface (you can also add/remove stocks there).
# "benchmark" is the ETF each stock's daily move is compared against, so the
# report can tell a stock-specific move from a sector-wide one.
PRESET_STOCKS = [
    {"ticker": "AAPL", "company": "Apple", "benchmark": "XLK"},
    {"ticker": "NVDA", "company": "NVIDIA", "benchmark": "SMH"},
    {"ticker": "MSFT", "company": "Microsoft", "benchmark": "XLK"},
    {"ticker": "ANT", "company": "Anthropic", "benchmark": "QQQ"},
    {"ticker": "MU", "company": "Micron Technology", "benchmark": "SMH"},
]

# Stocks that are ticked by default when the interface opens.
# Tip: keep this short while testing, since every stock is one crew run.
PORTFOLIO = [
    {"ticker": "AAPL", "company": "Apple", "benchmark": "XLK"},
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

# Email configuration (Gmail)
# Put these in your .env file (or set them directly here). Never paste the
# app password into the notebook.
#   EMAIL_SENDER=yourname@gmail.com
#   GMAIL_APP_PASSWORD=abcd efgh ijkl mnop   (a Google "App password", needs 2-Step Verification)
#   EMAIL_RECIPIENT=someone@example.com      (comma-separate several addresses)
load_env()
EMAIL_SENDER = "marimogojo@gmail.com"#os.getenv("EMAIL_SENDER", "")
EMAIL_RECIPIENT = "marimogojo@gmail.com"#os.getenv("EMAIL_RECIPIENT", "")
SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 465

def get_email_app_password():
#     load_env()
    return "kjfa tkof wzdk ysno" #os.getenv("GMAIL_APP_PASSWORD", "").replace(" ", "")

# News configuration
MAX_NEWS_PER_STOCK = 3
NEWS_LOOKBACK_HOURS = 24


# ----------------------------------------------------------------

try:
    import yfinance as yf
    YF_AVAILABLE = True
except ImportError:
    YF_AVAILABLE = False

def get_history(symbol, period="1y"):
    if not YF_AVAILABLE:
        return None
    try:
        df = yf.Ticker(symbol).history(period=period, auto_adjust=True)
        return df if df is not None and not df.empty else None
    except Exception as e:
        print(f"Could not fetch price data for {symbol}: {e}")
        return None


def pct(a, b):
    return round((a / b - 1) * 100, 2)


def market_snapshot():
    """Last close and change vs. the previous session for each index."""
    rows = []
    for symbol, name in MARKET_INDICES.items():
        df = get_history(symbol, "10d")
        if df is None or len(df) < 2:
            rows.append({"symbol": symbol, "name": name, "available": False})
            continue
        close = df["Close"]
        rows.append({
            "symbol": symbol,
            "name": name,
            "available": True,
            "as_of": close.index[-1].strftime("%Y-%m-%d"),
            "close": round(float(close.iloc[-1]), 2),
            "change_pct": pct(close.iloc[-1], close.iloc[-2]),
        })
    return rows


def price_signals(ticker, benchmark):
    """Trend, momentum, volatility and sector-relative move for one stock.

    Works with short histories (for example a recent IPO): windows that the
    history cannot cover are left as None and the trend label says so.
    """
    df = get_history(ticker, "1y")
    if df is None or len(df) < 3:
        return {"available": False}
    close = df["Close"]
    n = len(close)
    last = float(close.iloc[-1])

    def chg(days):
        return pct(last, close.iloc[-1 - days]) if n > days else None

    sma50 = float(close.rolling(50).mean().iloc[-1]) if n >= 50 else None
    sma200 = float(close.rolling(200).mean().iloc[-1]) if n >= 200 else None

    if sma50 is not None and sma200 is not None:
        if last > sma50 and last > sma200:
            trend = "Uptrend (price above 50- and 200-day averages)"
        elif last < sma50 and last < sma200:
            trend = "Downtrend (price below 50- and 200-day averages)"
        else:
            trend = "Mixed (price between its moving averages)"
    elif sma50 is not None:
        trend = ("Above its 50-day average (under 200 days of history)" if last > sma50
                 else "Below its 50-day average (under 200 days of history)")
    else:
        trend = f"Short history ({n} trading days): no moving-average trend available"

    sig = {
        "available": True,
        "as_of": close.index[-1].strftime("%Y-%m-%d"),
        "history_days": n,
        "last_close": round(last, 2),
        "change_1d_pct": chg(1),
        "change_5d_pct": chg(5),
        "change_1m_pct": chg(21),
        "change_since_first_close_pct": pct(last, close.iloc[0]),
        "sma_50": round(sma50, 2) if sma50 else None,
        "sma_200": round(sma200, 2) if sma200 else None,
        "trend": trend,
        "pct_from_high_in_history": pct(last, close.max()),
        "volatility_20d_annualised_pct": (
            round(float(close.pct_change().tail(20).std()) * math.sqrt(252) * 100, 1)
            if n >= 6 else None),
        "benchmark": benchmark,
    }

    bench = get_history(benchmark, "10d")
    if bench is not None and len(bench) >= 2:
        b = bench["Close"]
        sig["benchmark_change_1d_pct"] = pct(b.iloc[-1], b.iloc[-2])
        sig["move_vs_benchmark_pct_points"] = round(
            sig["change_1d_pct"] - sig["benchmark_change_1d_pct"], 2)
    return sig

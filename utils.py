import os
import math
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


# ----------------------------------------------------------------------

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
    """Trend, momentum, volatility and sector-relative move for one stock."""
    df = get_history(ticker, "1y")
    if df is None or len(df) < 60:
        return {"available": False}
    close = df["Close"]
    last = float(close.iloc[-1])
    sma50 = float(close.rolling(50).mean().iloc[-1])
    sma200 = float(close.rolling(200).mean().iloc[-1]) if len(close) >= 200 else None

    if sma200 is not None and last > sma50 and last > sma200:
        trend = "Uptrend (price above 50- and 200-day averages)"
    elif sma200 is not None and last < sma50 and last < sma200:
        trend = "Downtrend (price below 50- and 200-day averages)"
    else:
        trend = "Mixed (price between its moving averages)"

    sig = {
        "available": True,
        "as_of": close.index[-1].strftime("%Y-%m-%d"),
        "last_close": round(last, 2),
        "change_1d_pct": pct(last, close.iloc[-2]),
        "change_5d_pct": pct(last, close.iloc[-6]),
        "change_1m_pct": pct(last, close.iloc[-22]),
        "sma_50": round(sma50, 2),
        "sma_200": round(sma200, 2) if sma200 else None,
        "trend": trend,
        "pct_from_52w_high": pct(last, close.max()),
        "volatility_20d_annualised_pct": round(
            float(close.pct_change().tail(20).std()) * math.sqrt(252) * 100, 1),
        "benchmark": benchmark,
    }

    bench = get_history(benchmark, "10d")
    if bench is not None and len(bench) >= 2:
        b = bench["Close"]
        sig["benchmark_change_1d_pct"] = pct(b.iloc[-1], b.iloc[-2])
        sig["move_vs_benchmark_pct_points"] = round(
            sig["change_1d_pct"] - sig["benchmark_change_1d_pct"], 2)
    return sig
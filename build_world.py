"""Builds data/world.csv: returns and fundamentals for major index members."""
import re
import time
from io import StringIO
from pathlib import Path

import pandas as pd
import requests
import yfinance as yf

# market: (Wikipedia page, ticker column names, Yahoo suffix)
PAGES = {"US (S&P 500)": ("List_of_S%26P_500_companies", ("symbol",), ""),
         "UK (FTSE 100)": ("FTSE_100_Index", ("ticker", "epic"), ".L"),
         "Germany (DAX)": ("DAX", ("ticker",), ""),
         "Hong Kong (Hang Seng)": ("Hang_Seng_Index", ("ticker",), ".HK")}


def members():
    found = {}
    for path in Path("data").glob("index_*.csv"):
        for _, r in pd.read_csv(path).iterrows():
            found[r["Symbol"] + ".NS"] = ("India", r["Company Name"])
    for market, (page, columns, suffix) in PAGES.items():
        try:
            html = requests.get("https://en.wikipedia.org/wiki/" + page, headers={"User-Agent": "Mozilla/5.0"}, timeout=30).text
            for table in pd.read_html(StringIO(html)):
                col = next((c for c in table.columns if str(c).lower() in columns), None)
                if col is None or len(table) < 30:
                    continue
                for t in table[col].astype(str):
                    if suffix == ".HK":
                        t = re.sub(r"\D", "", t).zfill(4) + suffix
                    elif suffix == ".L":
                        t = t.rstrip(".").replace(".", "-") + suffix
                    elif market.startswith("US"):
                        t = t.replace(".", "-")
                    found[t] = (market, None)
                break
        except Exception as error:
            print(market, "NOT FETCHED", type(error).__name__)
    return found


found, rows = members(), []
for i, (code, (market, name)) in enumerate(found.items(), 1):
    try:
        stock = yf.Ticker(code)
        prices = stock.history(period="11y")["Close"].dropna()
        info = stock.info
        end = prices.index[-1]
        row = {"market": market, "symbol": code, "name": name or info.get("shortName", code),
               "sector": info.get("sector"), "as_of": str(end.date()),
               "roe": info.get("returnOnEquity"), "debt": info.get("debtToEquity"),
               "sales_growth": info.get("revenueGrowth"), "profit_growth": info.get("earningsGrowth"),
               "margin": info.get("operatingMargins"), "cash": info.get("freeCashflow"), "pe": info.get("trailingPE"),
               "vs_200day": prices.iloc[-1] / prices.tail(200).mean() - 1,
               "below_high": 1 - prices.iloc[-1] / prices.tail(252).max()}
        for years in (1, 2, 5, 10):
            target = end - pd.DateOffset(years=years)
            before = prices[:target]
            fresh = len(before) and (target - before.index[-1]).days <= 15
            row[f"x{years}"] = prices.iloc[-1] / before.iloc[-1] if fresh else None
        rows.append(row)
    except Exception:
        pass
    if i % 50 == 0:
        print(f"{i} of {len(found)}, {len(rows)} read", flush=True)
    time.sleep(0.3)

if len(rows) < len(found) * 0.8:
    raise SystemExit("Too many companies missing, nothing saved.")
pd.DataFrame(rows).to_csv("data/world.csv", index=False)
print("Done:", len(rows))

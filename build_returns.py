"""Builds data/returns.csv. Run it again whenever you want newer figures."""
import time

import pandas as pd
import yfinance as yf

listed = pd.read_csv("data/nse_companies.csv")
listed.columns = listed.columns.str.strip()
names = dict(zip(listed["SYMBOL"], listed["NAME OF COMPANY"]))
symbols = list(names)
rows = []

for start in range(0, len(symbols), 100):
    group = symbols[start:start + 100]
    data = yf.download([s + ".NS" for s in group], period="11y", interval="1d",
                       auto_adjust=True, progress=False, threads=True)["Close"]
    for s in group:
        code = s + ".NS"
        if code not in data:
            continue
        prices = data[code].dropna()
        if prices.empty:
            continue
        end = prices.index[-1]
        row = {"symbol": s, "name": names[s], "as_of": str(end.date())}
        for years in (1, 2, 5, 10):
            target = end - pd.DateOffset(years=years)
            before = prices[:target]
            fresh = not before.empty and (target - before.index[-1]).days <= 15
            row[f"x{years}"] = round(float(prices.iloc[-1] / before.iloc[-1]), 3) if fresh else None
        rows.append(row)
    print(f"{min(start + 100, len(symbols))} of {len(symbols)} done, {len(rows)} with prices", flush=True)
    time.sleep(2)

table = pd.DataFrame(rows)
if len(table) < len(symbols) * 0.8:
    raise SystemExit("Too many companies are missing, so nothing was saved. Try again later.")
# drop shares that have not traded recently
table = table[pd.to_datetime(table["as_of"]) >= pd.to_datetime(table["as_of"]).max() - pd.Timedelta(days=10)]
table.to_csv("data/returns.csv", index=False)
print("Done:", len(table), "companies saved")

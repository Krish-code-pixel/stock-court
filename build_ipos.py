"""Adds current and upcoming IPOs from NSE to data/ipos.csv. Old rows are kept."""
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import requests

OUTPUT = Path("data/ipos.csv")
SITE = "https://www.nseindia.com"
FEEDS = ["/api/all-upcoming-issues?category=ipo", "/api/ipo-current-issue"]

session = requests.Session()
session.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                        "Accept": "application/json,text/html", "Referer": SITE + "/"})
# NSE sets cookies on a normal page visit, and its data feeds expect them
session.get(SITE + "/market-data/all-upcoming-issues-ipo", timeout=30)

now = datetime.now(timezone(timedelta(hours=5, minutes=30))).strftime("%Y-%m-%d %H:%M")
rows = {}
if OUTPUT.exists():
    rows = {r["symbol"]: r for r in pd.read_csv(OUTPUT, dtype=str).fillna("").to_dict("records")}

for feed in FEEDS:
    reply = session.get(SITE + feed, timeout=30)
    reply.raise_for_status()
    for item in reply.json():
        symbol, name = item.get("symbol"), item.get("companyName")
        start, end = item.get("issueStartDate"), item.get("issueEndDate")
        if not (symbol and name and start and end):
            print("Skipped, unexpected fields:", sorted(item))
            continue
        row = rows.get(symbol, {})
        row.update(symbol=symbol, name=name, start=start, end=end, updated=now)
        for column, key in [("type", "series"), ("price", "issuePrice"), ("times", "noOfTime")]:
            if item.get(key) not in (None, "", "-"):
                row[column] = str(item[key])
                if column == "times":
                    row["times_at"] = now
        rows[symbol] = row

if not rows:
    raise SystemExit("NSE returned no IPOs, nothing saved.")
columns = ["symbol", "name", "type", "price", "start", "end", "times", "times_at", "updated"]
pd.DataFrame(rows.values(), columns=columns).to_csv(OUTPUT, index=False)
print("Done:", len(rows), "IPOs saved")

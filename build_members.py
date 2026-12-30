"""Builds data/constituents.csv: the companies inside each index."""
from datetime import date
from io import StringIO

import pandas as pd
import requests

HEADERS = {"User-Agent": "Mozilla/5.0"}
NSE = "https://nsearchives.nseindia.com/content/indices/ind_{}list.csv"
NSE_FILES = {"Nifty 50": "nifty50", "Nifty Next 50": "niftynext50", "Nifty Bank": "niftybank",
             "Nifty IT": "niftyit", "Nifty Pharma": "niftypharma", "Nifty Auto": "niftyauto",
             "Nifty FMCG": "niftyfmcg", "Nifty Metal": "niftymetal", "Nifty Realty": "niftyrealty"}
# (page, fewest and most rows that make sense)
WIKI = {"Sensex": ("BSE_SENSEX", 30, 31), 
        "S&P 500": ("List_of_S%26P_500_companies", 495, 510), "FTSE 100": ("FTSE_100_Index", 99, 102),
        "DAX": ("DAX", 40, 40), "Hang Seng": ("Hang_Seng_Index", 70, 100)}
rows = []


def fetch(url):
    reply = requests.get(url, headers=HEADERS, timeout=30)
    reply.raise_for_status()
    return reply.text


def add(index, companies, source):
    for company in companies:
        rows.append({"index": index, "company": str(company), "source": source, "fetched": str(date.today())})
    print(f"{index}: {len(companies)}")


def main():
    for index, code in NSE_FILES.items():
        try:
            table = pd.read_csv(StringIO(fetch(NSE.format(code))))
            add(index, list(table["Company Name"]), "NSE index file")
            table.to_csv(f"data/index_{code}.csv", index=False)
        except Exception as error:
            print(f"{index}: NOT FETCHED ({type(error).__name__})")

    for index, (page, low, high) in WIKI.items():
        try:
            found = None
            for table in pd.read_html(StringIO(fetch("https://en.wikipedia.org/wiki/" + page))):
                column = next((c for c in table.columns if str(c).lower() in ("company", "companies", "name", "security")), None)
                if column is not None and low <= len(table) <= high:
                    found = list(table[column])
                    break
            if found is None:
                raise ValueError("no matching table")
            add(index, found, "Wikipedia (not official)")
        except Exception as error:
            print(f"{index}: NOT FETCHED ({type(error).__name__})")

    try:
        import lxml.html
        page = lxml.html.fromstring(fetch("https://en.wikipedia.org/wiki/Dow_Jones_Industrial_Average"))
        found = page.xpath('//table[contains(., "Components of the Dow Jones Industrial Average")]//td//li')
        companies = list(dict.fromkeys(li.text_content().strip() for li in found))
        if len(companies) != 30:
            raise ValueError(f"found {len(companies)} names")
        add("Dow Jones", companies, "Wikipedia (not official)")
    except Exception as error:
        print(f"Dow Jones: NOT FETCHED ({error})")

    if rows:
        pd.DataFrame(rows).to_csv("data/constituents.csv", index=False)
        print("Saved")


if __name__ == "__main__":
    main()

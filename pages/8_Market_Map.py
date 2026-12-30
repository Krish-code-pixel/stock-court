from datetime import date
from io import StringIO

import pandas as pd
import requests
import streamlit as st
import yfinance as yf

st.set_page_config(page_title="The Atlas", layout="wide")

import os

PAGES = [("app.py", "The Dossier"), ("pages/1_The_Jury.py", "The Council"),
         ("pages/2_Promise_Tracker.py", "The Record"), ("pages/3_Thesis_Killer.py", "The Cross-Examination"),
         ("pages/4_Sealed_Verdict.py", "The Sealed Verdict"), ("pages/5_IPO_Report_Card.py", "The Debut"),
         ("pages/6_Case_File.py", "The Case File"), ("pages/7_Forensic_Lab.py", "The Forensic Lab"),
         ("pages/8_Market_Map.py", "The Atlas"), ("pages/9_Multibaggers.py", "The Multipliers")]
for path, label in PAGES:
    if os.path.exists(path):
        st.sidebar.page_link(path, label=label)


st.title("The Atlas")
st.caption("The world's famous market scoreboards, in simple words.")
st.write("An index is a basket of chosen shares. One number shows how the basket is doing, "
         "like a class average. If it goes up, the basket rose overall, not every share in it.")

# (name, Yahoo code or None, what it tracks)
INDICES = {
    "India": [
        ("Sensex", "^BSESN", "30 big, much-traded companies on the BSE."),
        ("Sensex Next 30", None, "The next 30 large companies after the Sensex, on the BSE."),
        ("Nifty 50", "^NSEI", "50 big, much-traded companies on the NSE."),
        ("Nifty Next 50", "^NSMIDCP", "The next 50 large companies after the Nifty 50."),
        ("Nifty Bank", "^NSEBANK", "Large, much-traded Indian banks."),
        ("Nifty IT", "^CNXIT", "Large Indian technology companies."),
        ("Nifty Pharma", "^CNXPHARMA", "Indian medicine makers."),
        ("Nifty Auto", "^CNXAUTO", "Vehicle and vehicle-part makers."),
        ("Nifty FMCG", "^CNXFMCG", "Everyday goods such as food and soap."),
        ("Nifty Metal", "^CNXMETAL", "Metal and mining companies."),
        ("Nifty Realty", "^CNXREALTY", "Property builders."),
        ("India VIX", "^INDIAVIX", "Not a basket of shares. It shows how much movement traders expect."),
    ],
    "United States": [
        ("Dow Jones", "^DJI", "30 large, well-known US companies."),
        ("S&P 500", "^GSPC", "About 500 large US companies."),
        ("Nasdaq Composite", "^IXIC", "Shares listed on the Nasdaq exchange, with many technology firms."),
    ],
    "Rest of the world": [
        ("Nikkei 225", "^N225", "225 leading companies in Japan."),
        ("Hang Seng", "^HSI", "Large companies listed in Hong Kong."),
        ("Shanghai Composite", "000001.SS", "Shares listed in Shanghai, China."),
        ("FTSE 100", "^FTSE", "100 large companies listed in London."),
        ("DAX", "^GDAXI", "40 large German companies."),
    ],
}


@st.cache_data(ttl=900, show_spinner=False)
def latest(code):
    prices = yf.Ticker(code).history(period="1y")["Close"].dropna()
    if len(prices) < 2:
        raise ValueError("no data")
    return (prices.iloc[-1], (prices.iloc[-1] / prices.iloc[-2] - 1) * 100,
            (prices.iloc[-1] / prices.iloc[0] - 1) * 100, f"{prices.index[-1]:%d %b %Y}")


NSE_CODES = {"Nifty 50": "nifty50", "Nifty Next 50": "niftynext50", "Nifty Bank": "niftybank",
             "Nifty IT": "niftyit", "Nifty Pharma": "niftypharma", "Nifty Auto": "niftyauto",
             "Nifty FMCG": "niftyfmcg", "Nifty Metal": "niftymetal", "Nifty Realty": "niftyrealty"}


@st.cache_data(ttl=86400, show_spinner=False)
def nse_members(code):
    """Today's member list from NSE, or the saved copy if NSE does not answer."""
    try:
        reply = requests.get(f"https://nsearchives.nseindia.com/content/indices/ind_{code}list.csv",
                             headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
        reply.raise_for_status()
        table = pd.read_csv(StringIO(reply.text))
        table[["Company Name", "Symbol"]]
        return table, f"NSE, fetched {date.today():%d %b %Y}"
    except Exception:
        return pd.read_csv(f"data/index_{code}.csv"), "saved copy of the NSE list"


@st.cache_data(ttl=86400, show_spinner=False)
def float_value(symbol):
    info = yf.Ticker(symbol + ".NS").info
    return float(info["floatShares"]) * float(info.get("currentPrice") or info["previousClose"])


def show_weights(name):
    try:
        table, source = nse_members(NSE_CODES[name])
    except Exception:
        st.caption("Company list not available right now.")
        return
    show = pd.DataFrame({"company": table["Company Name"]})
    if st.toggle("Show estimated weights", key="w_" + name):
        values = []
        with st.spinner("Calculating..."):
            for symbol in table["Symbol"]:
                try:
                    values.append(float_value(symbol))
                except Exception:
                    values.append(None)
        missing = sum(v is None for v in values)
        if missing:
            st.warning(f"Data for {missing} companies is missing, so weights are not shown. Try again later.")
        else:
            show["estimated weight %"] = (pd.Series(values) / sum(values) * 100).round(2)
            show = show.sort_values("estimated weight %", ascending=False)
            st.caption("Our estimate from freely traded shares x price (Yahoo Finance). NSE's official weights "
                       "differ, especially where NSE limits how big one company can be.")
    st.dataframe(show, hide_index=True, width="stretch")
    st.caption(f"Members: {source}.")


for tab, (region, items) in zip(st.tabs(list(INDICES)), INDICES.items()):
    with tab:
        columns = st.columns(2)
        for i, (name, code, words) in enumerate(items):
            with columns[i % 2].container(border=True):
                st.subheader(name)
                st.write(words)
                try:
                    value, day, year, when = latest(code)
                    st.metric(f"Points on {when}", f"{value:,.2f}", f"{day:+.2f}% on the day")
                    st.caption(f"Change over about one year: {year:+.1f}%")
                except Exception:
                    st.caption("Live number not available here.")
                if name in NSE_CODES:
                    with st.expander("Companies in it"):
                        show_weights(name)
                elif os.path.exists("data/constituents.csv"):
                    all_members = pd.read_csv("data/constituents.csv")
                    mine = all_members[all_members["index"] == name]
                    if len(mine):
                        with st.expander(f"Companies in it ({len(mine)})"):
                            st.dataframe(mine[["company"]], hide_index=True, width="stretch")
                            st.caption(f"Source: {mine['source'].iloc[0]}, fetched {mine['fetched'].iloc[0]}.")
                    else:
                        st.caption("Company list not available here.")

st.divider()
st.caption("Source for numbers: Yahoo Finance, may be delayed. Index rules and members change. Not investment advice.")

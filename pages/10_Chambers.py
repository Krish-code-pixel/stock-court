import json
from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st
import yfinance as yf

st.set_page_config(page_title="The Chambers", layout="wide")
from knowledge.layout import nav
nav()
import os


@st.cache_data
def names():
    listed = pd.read_csv("data/nse_companies.csv")
    listed.columns = listed.columns.str.strip()
    return dict(zip(listed["SYMBOL"], listed["NAME OF COMPANY"]))


@st.cache_data(ttl=3600, show_spinner=False)
def load(symbol):
    s = yf.Ticker(symbol + ".NS")
    out = (s.income_stmt, s.balance_sheet, s.cashflow, s.history(period="2y")["Close"].dropna())
    if any(x.empty for x in out):
        raise ValueError("no data")
    return out


def get(table, row, date_):
    try:
        x = float(table.loc[row, date_])
        return None if pd.isna(x) else x
    except (KeyError, ValueError, TypeError):
        return None


def measures(income, balance, cash, when):
    sales, profit = get(income, "Total Revenue", when), get(income, "Net Income", when)
    equity, debt = get(balance, "Stockholders Equity", when), get(balance, "Total Debt", when)
    ocf = get(cash, "Operating Cash Flow", when)
    older = [d for d in income.columns if d < when]
    before = get(income, "Total Revenue", max(older)) if older else None
    return {
        "Sales growth %": (sales / before - 1) * 100 if sales and before and before > 0 else None,
        "ROE %": profit / equity * 100 if profit is not None and equity and equity > 0 else None,
        "Debt to equity": debt / equity if debt is not None and equity and equity > 0 else None,
        "Cash per 1 of profit": ocf / profit if ocf is not None and profit and profit > 0 else None,
    }


# measure: (is it good?, the bull's words, the bear's words)
RULES = {
    "Sales growth %": (lambda x: x >= 10, "Sales are growing briskly", "Sales growth is slow"),
    "ROE %": (lambda x: x >= 15, "It earns well on owners' money", "It earns little on owners' money"),
    "Debt to equity": (lambda x: x <= 0.5, "It borrows little", "Borrowing is high"),
    "Cash per 1 of profit": (lambda x: x >= 0.8, "Profit is turning into cash", "Profit is not turning into cash"),
}


def sides(values):
    bull, bear = [], []
    for name, value in values.items():
        if value is None:
            continue
        good, yes, no = RULES[name]
        (bull if good(value) else bear).append(f"{yes if good(value) else no} ({name}: {value:.2f})")
    return bull, bear


st.title('The Chambers · Profit changes and watch list')
from knowledge.layout import brief
brief('What changed, and what do you already own?', 'A bigger profit can come from sales, lower tax or a one-off. These are not equal.', 'Challenge your reason in Thesis Guard.')
st.caption("Look closer: why it changed, your holdings, your watch list and a look back.")
symbol = st.selectbox("Company", list(names()), index=list(names()).index("TCS"), format_func=names().get)
why, holdings, watch, back = st.tabs(["Why did profit change?", "My holdings", "Watch list", "Time machine"])
try:
    income, balance, cash, prices = load(symbol)
    dates = sorted(set(income.columns) & set(balance.columns) & set(cash.columns))
except Exception:
    dates = []
    st.error("Company data is not available right now.")

if len(dates) >= 2:
    old, new = dates[-2], dates[-1]
    with why:
        rows = ["Total Revenue", "Operating Income", "Pretax Income", "Tax Provision", "Net Income"]
        o = [get(income, r, old) for r in rows]
        n = [get(income, r, new) for r in rows]
        if None in o + n:
            st.info("Some lines are missing, so the change cannot be split.")
        else:
            d = [b - a for a, b in zip(o, n)]
            parts = {"Sales": d[0], "Operating costs": d[1] - d[0], "Other income and interest": d[2] - d[1],
                     "Tax": -d[3], "Minority and other items": d[4] - (d[2] - d[3])}
            divisor, unit = (1e6, "US$ million") if symbol == "INFY" else (1e7, "₹ crore")
            st.subheader(f"Profit {'rose' if d[4] >= 0 else 'fell'} by {abs(d[4]) / divisor:,.0f} ({unit})")
            st.bar_chart(pd.Series({k: v / divisor for k, v in parts.items()}))
            for name, v in parts.items():
                st.write(f"**{name}** {'added' if v >= 0 else 'took away'} {abs(v) / divisor:,.0f}")
            st.caption(f"Year ending {new:%b %Y} against {old:%b %Y}. The five parts add up to the change.")
    with back:
        bull, bear = sides(measures(income, balance, cash, old))
        start = old + pd.DateOffset(days=90)
        if prices.index.tz is not None:
            start = start.tz_localize(prices.index.tz)
        after = prices[prices.index >= start]
        if len(after) < 2 or (after.index[0] - start).days > 15:
            st.info("Not enough price history to look back.")
        else:
            st.write(f"Using the report for {old:%b %Y}: **{len(bull)} strengths, {len(bear)} warnings.**")
            st.metric(f"Price since {after.index[0]:%d %b %Y}", f"{(after.iloc[-1] / after.iloc[0] - 1) * 100:+.1f}%")
            for point in bear:
                st.write("• " + point)
            st.caption("One company over one period proves nothing about the rules. Yahoo may show restated figures.")

with holdings:
    lists = {p.stem.replace("index_", ""): pd.read_csv(p) for p in Path("data").glob("index_*.csv")}
    shares = st.multiselect("Shares you hold or are considering", list(names()), format_func=names().get)
    funds = st.multiselect("Index funds (by index)", sorted(lists))
    for share in shares:
        inside = [f for f in funds if share in set(lists[f]["Symbol"])]
        st.write(f"**{share}**: " + (f"also inside {', '.join(inside)}" if inside else "not inside the chosen funds"))
    for i, a in enumerate(funds):
        for b in funds[i + 1:]:
            common = set(lists[a]["Symbol"]) & set(lists[b]["Symbol"])
            st.write(f"**{a}** and **{b}** share {len(common)} companies.")
    st.caption("Counts of companies, not of money. Nothing you enter is saved.")

with watch:
    watched = st.multiselect("Companies to watch", list(names()), format_func=names().get, max_selections=8)
    upload = st.file_uploader("Upload last time's file to see changes", type="json")
    try:
        previous = json.load(upload)["companies"] if upload else {}
    except (ValueError, KeyError, TypeError):
        previous = {}
        st.error("That is not a watch list file.")
    now = {}
    for s in watched or list(previous):
        try:
            i, b, c, _ = load(s)
            now[s] = measures(i, b, c, max(set(i.columns) & set(b.columns) & set(c.columns)))
        except Exception:
            st.caption(f"{s}: not available.")
    for s, values in now.items():
        st.subheader(s)
        for name, value in values.items():
            was = previous.get(s, {}).get(name)
            text = "missing" if value is None else f"{value:.2f}"
            if was is not None and value is not None and f"{was:.2f}" != text:
                text += f" (was {was:.2f})"
            st.write(f"{name}: {text}")
    if now:
        st.download_button("Save this watch list", json.dumps({"date": str(date.today()), "companies": now}), "watchlist.json")
st.caption("For learning only, not investment advice.")

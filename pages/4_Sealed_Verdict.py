import json
from datetime import date

import streamlit as st
from knowledge.layout import brief
from knowledge.companies import is_financial, names, pick
import yfinance as yf

st.set_page_config(page_title="The Sealed Verdict", layout="wide")

st.sidebar.page_link("pages/0_Start_Here.py", label="Start Here")
st.sidebar.page_link("app.py", label="The Dossier")
st.sidebar.page_link("pages/1_The_Jury.py", label="The Council")
st.sidebar.page_link("pages/2_Promise_Tracker.py", label="The Record")
st.sidebar.page_link("pages/3_Thesis_Killer.py", label="The Cross-Examination")
st.sidebar.page_link("pages/4_Sealed_Verdict.py", label="The Sealed Verdict")
st.sidebar.page_link("pages/5_IPO_Report_Card.py", label="The Debut")
st.sidebar.page_link("pages/7_Forensic_Lab.py", label="The Forensic Lab")
st.sidebar.page_link("pages/8_Market_Map.py", label="The Atlas")
st.sidebar.page_link("pages/9_Multibaggers.py", label="The Multipliers")
st.sidebar.page_link("pages/6_Case_File.py", label="The Case File")

st.title("The Sealed Verdict")
st.caption("Write your reasons today. Face them later.")

brief('Will your reason still be true later?',
      'Writing it down now stops you from quietly changing your story.',
      'Come back after the next yearly report.')

COMPANIES = ["TCS", "INFY", "HCLTECH", "WIPRO", "TECHM",
             "LTM", "PERSISTENT", "COFORGE", "MPHASIS", "OFSS"]


@st.cache_data(ttl=3600, show_spinner=False)
def facts(symbol):
    stock = yf.Ticker(symbol + ".NS")
    income, balance = stock.income_stmt, stock.balance_sheet
    sales = income.loc["Total Revenue"].dropna().sort_index()
    profit = income.loc["Net Income"].dropna().sort_index()
    equity = float(balance.loc["Stockholders Equity"].dropna().sort_index().iloc[-1])
    debt = float(balance.loc["Total Debt"].dropna().sort_index().iloc[-1])
    if len(sales) < 2 or equity <= 0:
        raise ValueError("not enough data")
    return {
        "report": str(sales.index[-1].date()),
        "Sales growth %": float((sales.iloc[-1] / sales.iloc[-2] - 1) * 100),
        "ROE %": float(profit.iloc[-1] / equity * 100),
        "Debt to equity": debt / equity,
    }


def load(symbol):
    try:
        return facts(symbol)
    except Exception:
        st.error("Data is not available right now. Please try again later.")
        st.stop()


# (number, default, passes when, simple words)
TESTS = [
    ("Sales growth %", 8.0, "at least", "Sales must grow at least this much in a year."),
    ("ROE %", 15.0, "at least", "Owners' 100 rupees must earn at least this much."),
    ("Debt to equity", 0.5, "at most", "Borrowing must stay this low."),
]

seal_tab, open_tab = st.tabs(["Seal a new verdict", "Open a sealed verdict"])

with seal_tab:
    symbol = pick()
    reason = st.text_area("Why do you like it?")
    now = load(symbol)
    limits = {}
    for name, default, rule, words in [t for t in TESTS if not (t[0] == "Debt to equity" and is_financial(symbol))]:
        limits[name] = st.number_input(f"{name}: {rule}", value=default, help=words)
        st.caption(f"{words} Latest: {now[name]:.2f}")

    if reason.strip():
        sealed = {"company": symbol, "sealed_on": str(date.today()),
                  "report": now["report"], "reason": reason, "limits": limits}
        st.download_button("Seal and download", json.dumps(sealed, indent=2),
                           file_name=f"verdict_{symbol}_{date.today()}.json")
        st.caption("Keep this file. It relies on your honesty, because a file can be edited.")
    else:
        st.info("Write your reason to seal it.")

with open_tab:
    upload = st.file_uploader("Upload your sealed file", type="json")
    if upload:
        try:
            old = json.load(upload)
            company = old["company"]
            assert company in names()
            st.subheader(f"{company}, sealed on {old['sealed_on']}")
            st.text(old["reason"])
            current = load(company)
            if current["report"] == old["report"]:
                st.info("No new yearly report since you sealed this. Come back after the next one.")
            for name, _, rule, _ in TESTS:
                if name not in old["limits"]:
                    continue
                value, limit = current[name], float(old["limits"][name])
                passed = value >= limit if rule == "at least" else value <= limit
                mark = "✓ Held" if passed else "✕ Broke"
                st.markdown(f"**{mark}**: {name} is {value:.2f} (you said {rule} {limit:.2f})")
            st.caption(f"Source: Yahoo Finance annual report data for the year ending {current['report']}.")
        except (KeyError, ValueError, TypeError, AssertionError):
            st.error("This does not look like a sealed verdict file.")

st.divider()
st.caption("For learning only, not investment advice.")

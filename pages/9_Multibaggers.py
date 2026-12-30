import os

import pandas as pd
import streamlit as st

st.set_page_config(page_title="The Multipliers", layout="wide")

PAGES = [("app.py", "The Dossier"), ("pages/1_The_Jury.py", "The Council"),
         ("pages/2_Promise_Tracker.py", "The Record"), ("pages/3_Thesis_Killer.py", "The Cross-Examination"),
         ("pages/4_Sealed_Verdict.py", "The Sealed Verdict"), ("pages/5_IPO_Report_Card.py", "The Debut"),
         ("pages/6_Case_File.py", "The Case File"), ("pages/7_Forensic_Lab.py", "The Forensic Lab"),
         ("pages/8_Market_Map.py", "The Atlas"), ("pages/9_Multibaggers.py", "The Multipliers")]
for path, label in PAGES:
    if os.path.exists(path):
        st.sidebar.page_link(path, label=label)


st.title("The Multipliers")
st.caption("Shares whose price at least doubled. A record of the past, not a list to buy.")
st.write("A multibagger is a share that became many times its old price. "
         "2x means the price doubled, a 100% return.")

if not os.path.exists("data/returns.csv"):
    st.info("The returns file has not been built yet. Run: python build_returns.py")
    st.stop()

table = pd.read_csv("data/returns.csv")
st.caption(f"Prices up to {table['as_of'].max()}. Companies checked: {len(table):,}.")

level = st.radio("At least", [2, 3, 5, 10], horizontal=True, format_func=lambda x: f"{x}x")
for tab, years in zip(st.tabs(["1 year", "2 years", "5 years", "10 years"]), [1, 2, 5, 10]):
    with tab:
        column = f"x{years}"
        old_enough = table.dropna(subset=[column])
        winners = old_enough[old_enough[column] >= level].sort_values(column, ascending=False)
        a, b = st.columns(2)
        a.metric(f"Reached {level}x or more", f"{len(winners):,}")
        b.metric("Had enough history", f"{len(old_enough):,}")
        show = pd.DataFrame({
            "Company": winners["name"], "Symbol": winners["symbol"],
            "Times": winners[column].map(lambda v: f"{v:,.1f}x"),
            "Return": winners[column].map(lambda v: f"{(v - 1) * 100:,.0f}%"),
        })
        st.dataframe(show, hide_index=True, width="stretch", height=800)

st.divider()
st.caption("Source: Yahoo Finance adjusted prices and the NSE main-board list. Delisted companies are missing, "
           "so the past looks better than it was. Splits or data errors can distort a figure; check before relying on it. "
           "Past rises do not predict future rises. Not investment advice.")

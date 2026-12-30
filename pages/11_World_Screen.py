import os

import pandas as pd
import streamlit as st

st.set_page_config(page_title="The World Screen", layout="wide")
from knowledge.layout import nav
nav()
import os

st.title('The World Screen · Shares to study')
from knowledge.layout import brief
brief('Which solid businesses has the price ignored?', 'A quiet share can be an opportunity or a warning.', 'Find out why it is quiet before believing it is cheap.')
st.caption("Members of major indices in India, the US, the UK, Germany and Hong Kong.")
if not os.path.exists("data/world.csv"):
    st.info("Data not built yet. Run: python build_world.py")
    st.stop()
table = pd.read_csv("data/world.csv")
market = st.selectbox("Market", ["All"] + sorted(table["market"].unique()))
if market != "All":
    table = table[table["market"] == market]
st.caption(f"Prices up to {table['as_of'].max()}. Companies read: {len(table)}.")
latest = table.groupby("market")["as_of"].transform("max")
behind = (pd.to_datetime(latest) - pd.to_datetime(table["as_of"])).dt.days > 7
if behind.any():
    st.caption(f"Companies with prices more than a week behind the rest of their market: {behind.sum()}. "
               "Check the date in the table.")
gems, multi = st.tabs(["Strong business, quiet price", "Multibaggers"])

with gems:
    st.write("Companies passing our business tests whose share price has barely moved in a year.")
    roe = st.slider("Lowest return on equity (%)", 5, 40, 15)
    debt = st.slider("Highest debt to equity", 0.0, 3.0, 0.8)
    rise = st.slider("Price rise in one year no more than (%)", -20, 30, 10)
    usable = table[table["sector"].notna() & (table["sector"] != "Financial Services")]
    usable = usable.dropna(subset=["roe", "debt", "sales_growth", "profit_growth", "cash", "x1"])
    good = usable[(usable["roe"] * 100 >= roe) & (usable["debt"] / 100 <= debt) & (usable["sales_growth"] > 0.05)
                  & (usable["profit_growth"] > 0.05) & (usable["cash"] > 0) & (usable["x1"] <= 1 + rise / 100)]
    st.metric("Passed", f"{len(good)} of {len(usable)} with full data")
    st.dataframe(pd.DataFrame({
        "Company": good["name"], "Market": good["market"], "ROE %": (good["roe"] * 100).round(1),
        "Sales growth %": (good["sales_growth"] * 100).round(1), "Profit growth %": (good["profit_growth"] * 100).round(1),
        "P/E": good["pe"].round(1), "1-year price %": ((good["x1"] - 1) * 100).round(1),
        "Vs 200-day average %": (good["vs_200day"] * 100).round(1),
        "Below 1-year high %": (good["below_high"] * 100).round(1),
        "Prices as of": good["as_of"],
    }), hide_index=True, width="stretch")
    st.warning("A quiet price is not proof that it will rise. The market may know something these numbers do not: "
               "slowing orders, a one-off profit or a high starting price. Treat this as a list to investigate. "
               "Banks and insurers are left out.")

with multi:
    years = st.radio("Over", [1, 2, 5, 10], horizontal=True, format_func=lambda y: f"{y} years")
    level = st.radio("At least", [2, 3, 5, 10], horizontal=True, format_func=lambda x: f"{x}x")
    st.caption("Outside India only. Indian shares are in The Multipliers.")
    won = table[(table["market"] != "India") & (table[f"x{years}"] >= level)].sort_values(f"x{years}", ascending=False)
    st.dataframe(pd.DataFrame({
        "Company": won["name"], "Market": won["market"],
        "Times": won[f"x{years}"].map(lambda v: f"{v:,.1f}x"),
        "Return": won[f"x{years}"].map(lambda v: f"{(v - 1) * 100:,.0f}%"),
        "Prices as of": won["as_of"],
    }), hide_index=True, width="stretch")
    st.caption("Only today's index members, so past winners look more common than they were. Returns are in local currency.")
st.caption("Source: Yahoo Finance and index lists. Our own screening rules. Not investment advice.")

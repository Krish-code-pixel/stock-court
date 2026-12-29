import pandas as pd
import streamlit as st
import yfinance as yf


@st.cache_data
def names():
    listed = pd.read_csv("data/nse_companies.csv")
    listed.columns = listed.columns.str.strip()
    return {s: f"{n} ({s})" for s, n in zip(listed["SYMBOL"], listed["NAME OF COMPANY"])}


def pick(label="Company"):
    """One company search, remembered across pages."""
    if "company" not in st.session_state:
        st.session_state["company"] = st.session_state.get("symbol", "TCS")
    chosen = st.selectbox(label, list(names()), format_func=names().get, key="company")
    st.session_state["symbol"] = chosen
    return chosen


@st.cache_data(ttl=3600, show_spinner=False)
def _sector(symbol):
    sector = yf.Ticker(symbol + ".NS").info.get("sector")
    if not sector:
        raise ValueError("no sector")
    return sector


def is_financial(symbol):
    try:
        return _sector(symbol) == "Financial Services"
    except Exception:
        return False

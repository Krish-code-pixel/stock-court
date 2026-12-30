import streamlit as st
import yfinance as yf


@st.cache_data(ttl=3600, show_spinner=False)
def load(symbol):
    stock = yf.Ticker(symbol + ".NS")
    income, balance, cash = stock.income_stmt, stock.balance_sheet, stock.cashflow
    prices = stock.history(period="5y")["Close"].dropna()
    if income.empty or balance.empty or prices.empty:
        raise ValueError("missing data")
    try:
        currency = stock.info.get("financialCurrency")
    except Exception:
        currency = None
    currency = currency or ("USD" if symbol == "INFY" else "INR")
    rate = 1.0
    if currency == "USD":
        rate = float(yf.Ticker("INR=X").history(period="5d")["Close"].dropna().iloc[-1])
    try:
        value = float(stock.fast_info["marketCap"])
    except Exception:
        value = None
    try:
        dividends = stock.dividends
    except Exception:
        dividends = None
    return income, balance, cash, prices, value, rate, dividends


def series(table, row):
    """Yearly values, oldest first. Empty if the line is missing."""
    try:
        return [float(x) for x in table.loc[row].dropna().sort_index()]
    except Exception:
        return []


def latest(table, row):
    values = series(table, row)
    return values[-1] if values else None


def change(table, row):
    """Percent change between the last two yearly reports."""
    values = series(table, row)
    if len(values) < 2 or values[-2] <= 0:
        return None
    return (values[-1] / values[-2] - 1) * 100


def ratio(a, b):
    return None if a is None or b is None or b <= 0 else a / b

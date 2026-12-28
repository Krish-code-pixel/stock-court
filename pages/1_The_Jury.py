import pandas as pd
import streamlit as st
import yfinance as yf

st.set_page_config(page_title="The Council", layout="wide")

st.sidebar.page_link("app.py", label="The Dossier")
st.sidebar.page_link("pages/1_The_Jury.py", label="The Council")
st.title("The Council")
st.caption("Great investing minds, one set of facts. No advice.")

COMPANIES = ["TCS", "INFY", "HCLTECH", "WIPRO", "TECHM",
             "LTM", "PERSISTENT", "COFORGE", "MPHASIS", "OFSS"]

# (number, sign, limit, simple meaning)
RULES = {
    "Benjamin Graham: buy cheap and safe": [
        ("P/E", "<=", 15, "You pay 15 rupees or less for 1 rupee of yearly profit."),
        ("P/B", "<=", 1.5, "The price is not much more than what the owners have in the books."),
        ("Current ratio", ">=", 2, "It has 2 rupees ready for every 1 rupee due soon."),
    ],
    "Warren Buffett: strong business": [
        ("ROE %", ">=", 15, "Owners' 100 rupees earns at least 15 in a year."),
        ("Debt to equity", "<=", 0.5, "It borrows little."),
        ("Spare cash (crore)", ">", 0, "Money is left after paying for what it needs."),
    ],
    "Peter Lynch: fair price for growth": [
        ("PEG", "<=", 1, "The price tag is not bigger than the profit growth."),
        ("Debt to equity", "<=", 0.35, "It borrows very little."),
    ],
}


def get(table, row):
    try:
        return float(table.loc[row].dropna().iloc[0])
    except Exception:
        return None


def divide(a, b):
    if a is None or b is None or b <= 0:
        return None
    return a / b


@st.cache_data(ttl=3600, show_spinner=False)
def facts(symbol):
    stock = yf.Ticker(symbol + ".NS")
    income, balance = stock.income_stmt, stock.balance_sheet
    if income.empty or balance.empty:
        raise ValueError("no reports")

    try:
        currency = stock.info.get("financialCurrency")
    except Exception:
        currency = None
    currency = currency or ("USD" if symbol == "INFY" else "INR")
    rate = 1.0
    if currency == "USD":
        rate = float(yf.Ticker("INR=X").history(period="5d")["Close"].iloc[-1])

    value = stock.fast_info["marketCap"]
    profit = get(income, "Net Income")
    equity = get(balance, "Stockholders Equity")
    fcf = get(stock.cashflow, "Free Cash Flow")

    pe = divide(value, None if profit is None else profit * rate)
    roe = divide(profit, equity)

    peg = None
    if "Net Income" in income.index:
        years = income.loc["Net Income"].dropna()
        if len(years) >= 3 and years.iloc[0] > 0 and years.iloc[-1] > 0:
            growth = (years.iloc[0] / years.iloc[-1]) ** (1 / (len(years) - 1)) - 1
            if pe is not None:
                peg = pe / (growth * 100) if growth > 0 else float("inf")

    prices = stock.history(period="1y")["Close"]

    return {
        "P/E": pe,
        "P/B": divide(value, None if equity is None else equity * rate),
        "Current ratio": divide(get(balance, "Current Assets"), get(balance, "Current Liabilities")),
        "ROE %": None if roe is None else roe * 100,
        "Debt to equity": divide(get(balance, "Total Debt"), equity),
        "Spare cash (crore)": None if fcf is None else fcf * rate / 10000000,
        "PEG": peg,
        "1-year price change %": float((prices.iloc[-1] / prices.iloc[0] - 1) * 100),
    }


def check(x, sign, limit):
    if x is None or pd.isna(x):
        return "No data"
    passed = x <= limit if sign == "<=" else x >= limit if sign == ">=" else x > limit
    return "Pass" if passed else "Fail"


data = {}
with st.spinner("The council is reading the reports..."):
    for symbol in COMPANIES:
        try:
            data[symbol] = facts(symbol)
        except Exception:
            st.caption(f"{symbol}: data not available right now.")

if not data:
    st.stop()

st.subheader("Scoreboard")
st.caption("Each box shows how many rules passed.")
board = []
for symbol, f in data.items():
    row = {"Company": symbol}
    for investor, rules in RULES.items():
        passed = sum(check(f[m], s, l) == "Pass" for m, s, l, _ in rules)
        row[investor.split(":")[0]] = f"{passed} of {len(rules)}"
    row["1-year price change %"] = round(f["1-year price change %"], 1)
    board.append(row)
st.dataframe(pd.DataFrame(board), hide_index=True, width="stretch")

tabs = st.tabs([name.split(":")[0] for name in RULES])
for tab, (investor, rules) in zip(tabs, RULES.items()):
    with tab:
        st.subheader(investor)
        for metric, sign, limit, words in rules:
            st.markdown(f"**{metric} {sign} {limit}**: {words}")
        table = [{"Company": s, **{m: check(f[m], sg, l) for m, sg, l, _ in rules}}
                 for s, f in data.items()]
        st.dataframe(pd.DataFrame(table), hide_index=True, width="stretch")

with st.expander("Words explained"):
    st.markdown("""
**P/E**: rupees you pay for 1 rupee of yearly profit.

**P/B**: price compared with what the owners have in the books.

**Current ratio**: money and things usable soon, compared with bills due soon.

**ROE**: what the owners' 100 rupees earns in a year.

**Debt to equity**: borrowed money compared with the owners' own money.

**PEG**: P/E compared with how fast profit grows each year.
""")

st.divider()
st.caption("For learning only, not investment advice. These are simplified rules inspired by "
           "each investor; they have not reviewed these companies. Data from Yahoo Finance "
           "may be wrong or delayed.")

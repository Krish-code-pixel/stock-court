import json
from datetime import date

import streamlit as st
import yfinance as yf
from knowledge.layout import brief, tally, nav
from knowledge.companies import is_financial, names, pick

st.set_page_config(page_title="Thesis Guard", layout="wide")
nav()

st.title('Thesis Guard · Test and lock my reason')
st.caption("Challenge your reason, lock it, and face it later.")
brief("Is your reason still true?",
      "It is easy to buy for one reason and quietly switch to another.",
      "Lock your tests today and come back after the next yearly report.")

symbol = pick()

@st.cache_data(ttl=3600, show_spinner=False)
def load(ticker):
    stock = yf.Ticker(ticker + ".NS")
    income, balance, cash = stock.income_stmt, stock.balance_sheet, stock.cashflow
    prices = stock.history(period="1y")["Close"].dropna()
    if income.empty or balance.empty or cash.empty or prices.empty:
        raise ValueError("missing data")
    try:
        currency = stock.info.get("financialCurrency")
    except Exception:
        currency = None
    currency = currency or ("USD" if ticker == "INFY" else "INR")
    rate = 1.0
    if currency == "USD":
        rate = float(yf.Ticker("INR=X").history(period="5d")["Close"].iloc[-1])
    try:
        value = float(stock.fast_info["marketCap"])
    except Exception:
        value = None
    return income, balance, cash, prices, value, rate


def series(table, row):
    """Yearly values, oldest first."""
    try:
        return table.loc[row].dropna().sort_index()
    except Exception:
        return []


def latest(table, row):
    values = series(table, row)
    return float(values.iloc[-1]) if len(values) else None


def yearly_growth(table, row):
    values = series(table, row)
    if len(values) < 3 or values.iloc[0] <= 0 or values.iloc[-1] <= 0:
        return None
    years = (values.index[-1] - values.index[0]).days / 365.25
    return ((values.iloc[-1] / values.iloc[0]) ** (1 / years) - 1) * 100


def ratio(a, b):
    return None if a is None or b is None or b <= 0 else a / b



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


def verdict_facts(symbol):
    try:
        return facts(symbol)
    except Exception:
        st.error("Data is not available right now. Please try again later.")
        return None


# (number, default, passes when, simple words)
TESTS = [
    ("Sales growth %", 8.0, "at least", "Sales must grow at least this much in a year."),
    ("ROE %", 15.0, "at least", "Owners' 100 rupees must earn at least this much."),
    ("Debt to equity", 0.5, "at most", "Borrowing must stay this low."),
]


def price_now(company):
    try:
        return float(yf.Ticker(company + ".NS").history(period="5d")["Close"].dropna().iloc[-1])
    except Exception:
        return None


MUST_BE_TRUE = {
    "It looks cheap": "Profit must grow enough that the low price turns out to be a mistake.",
    "It is growing fast": "Growth must speed up, and you should know what will drive it.",
    "It is a strong business": "The weak figure must be temporary, with a reason you can name.",
    "It has little debt": "The company must be able to pay its bills comfortably.",
    "Its profit turns into cash": "The missing cash must arrive in later years.",
    "The share price has been rising": "The business, not just the mood, must justify the price.",
}

def challenge():
    reasons = st.multiselect("Why do you like it?", list(MUST_BE_TRUE))
    if not reasons:
        st.info("Choose at least one reason.")
        return
    try:
        with st.spinner("Gathering evidence..."):
            income, balance, cash, prices, value, rate = load(symbol)
    except Exception:
        st.error("The data is not available right now. Please try again later.")
        return

    INCOME = "Yahoo Finance, annual income statement"
    BALANCE = "Yahoo Finance, annual balance sheet"
    CASH = "Yahoo Finance, annual cash flow statement"
    MARKET = "Yahoo Finance, market data and annual reports"


    def test(number, is_against, text, source):
        """text has {} where the number goes."""
        if number is None:
            return ("missing", text.replace("{}", "not available"), source)
        return ("against" if is_against(number) else "clear", text.format(f"{number:,.1f}"), source)


    profit = latest(income, "Net Income")
    equity = latest(balance, "Stockholders Equity")

    checks = {}

    pe = ratio(value, None if profit is None else profit * rate)
    checks["It looks cheap"] = [
        test(pe, lambda x: x > 25, "You pay {} rupees for 1 rupee of yearly profit (our limit: 25).", MARKET),
        test(yearly_growth(income, "Net Income"), lambda x: x < 8,
             "Profit grew {}% a year. Slow growth can explain a low price (our limit: 8%).", INCOME),
    ]

    checks["It is growing fast"] = [
        test(yearly_growth(income, "Total Revenue"), lambda x: x < 10,
             "Sales grew {}% a year over the available years (our limit: 10%).", INCOME),
        test(yearly_growth(income, "Net Income"), lambda x: x < 10,
             "Profit grew {}% a year over the available years (our limit: 10%).", INCOME),
    ]

    roe = ratio(profit, equity)
    operating = series(income, "Operating Income")
    sales = series(income, "Total Revenue")
    margin_change = None
    if len(operating) >= 2 and len(sales) >= 2:
        margins = (operating / sales).dropna().sort_index()
        if len(margins) >= 2:
            margin_change = float((margins.iloc[-1] - margins.iloc[0]) * 100)
    checks["It is a strong business"] = [
        test(None if roe is None else roe * 100, lambda x: x < 15,
             "Owners' 100 rupees earned {} in the latest year (our limit: 15).", BALANCE),
        test(margin_change, lambda x: x < -1,
             "Money kept from each 100 rupees of sales changed by {} rupees (a fall over 1 counts).", INCOME),
    ]

    debt = ratio(latest(balance, "Total Debt"), equity)
    current = ratio(latest(balance, "Current Assets"), latest(balance, "Current Liabilities"))
    checks["It has little debt"] = [
        test(debt, lambda x: x > 0.5, "Borrowed money is {} times the owners' money (our limit: 0.5).", BALANCE),
        test(current, lambda x: x < 1.5,
             "It has {} rupees ready for each rupee due soon (our limit: 1.5).", BALANCE),
    ]

    cash_ratio = ratio(latest(cash, "Operating Cash Flow"), profit)
    checks["Its profit turns into cash"] = [
        test(cash_ratio, lambda x: x < 0.8,
             "{} rupees of cash came in for each rupee of profit (our limit: 0.8).", CASH),
        test(yearly_growth(cash, "Free Cash Flow"), lambda x: x < 0,
             "Spare cash changed by {}% a year.", CASH),
    ]

    checks["The share price has been rising"] = [
        test(float((prices.iloc[-1] / prices.iloc[0] - 1) * 100), lambda x: x <= 0,
             "The price changed by {}% in one year.", "Yahoo Finance, share prices"),
        test(float((1 - prices.iloc[-1] / prices.max()) * 100), lambda x: x > 15,
             "It is {}% below its highest price of the year (our limit: 15%).", "Yahoo Finance, share prices"),
    ]

    if is_financial(symbol):
        for r in ["It has little debt", "Its profit turns into cash"]:
            checks[r] = [("missing", "This test does not apply to banks, insurers or lenders.", "Our rule")]

    marks = [c[0] for r in reasons for c in checks[r]]
    tally(st.empty(), marks.count("clear"), marks.count("against"), marks.count("missing"))
    for reason in reasons:
        with st.container(border=True):
            st.subheader(reason)
            for status, text, source in checks[reason]:
                mark = {"against": "✕", "clear": "✓", "missing": "–"}[status]
                st.markdown(f"**{mark}**  {text}")
                st.caption(f"Source: {source}")
            if any(c[0] == "against" for c in checks[reason]):
                st.markdown(f"**For you to be right:** {MUST_BE_TRUE[reason]}")
    st.caption("Limits are our own simple screening rules. Surviving them does not make a stock good.")


def lock():
    reason = st.text_area("Write your reason in your own words")
    now = verdict_facts(symbol)
    if not now:
        return
    limits = {}
    bank = is_financial(symbol)
    for name, default, rule, words in TESTS:
        if bank and name == "Debt to equity":
            continue
        limits[name] = st.number_input(f"{name}: {rule}", value=default, help=words)
        st.caption(f"{words} Latest: {now[name]:.2f}")
    if not reason.strip():
        st.info("Write your reason to lock it.")
        return
    sealed = {"company": symbol, "sealed_on": str(date.today()), "report": now["report"],
              "reason": reason, "limits": limits, "price": price_now(symbol)}
    st.download_button("Lock and download", json.dumps(sealed, indent=2),
                       file_name=f"thesis_{symbol}_{date.today()}.json")
    st.caption("Keep this file. It relies on your honesty, because a file can be edited.")


def check_back():
    upload = st.file_uploader("Upload your locked file", type="json")
    if not upload:
        return
    try:
        old = json.load(upload)
        company = old["company"]
        assert company in names()
        st.subheader(f"{company}, locked on {old['sealed_on']}")
        st.text(old["reason"])
        current = verdict_facts(company)
        if not current:
            return
        new_report = current["report"] != old["report"]
        if not new_report:
            st.info("No new yearly report since you locked this. Come back after the next one.")
        broke = 0
        for name, _, rule, _ in TESTS:
            if name not in old["limits"]:
                continue
            value, limit = current[name], float(old["limits"][name])
            passed = value >= limit if rule == "at least" else value <= limit
            broke += not passed
            st.markdown(f"**{'✓ Held' if passed else '✕ Broke'}**: {name} is {value:.2f} (you said {rule} {limit:.2f})")
        now_price = price_now(company)
        if old.get("price") and now_price:
            move = (now_price / float(old["price"]) - 1) * 100
            st.subheader("Right, or just lucky?")
            st.metric("Price since you locked it", f"{move:+.1f}%")
            if not new_report:
                st.write("Too early to say: there are no new results yet.")
            elif move > 0 and broke:
                st.write("The price rose, but part of your reason broke. Luck may have helped.")
            elif move > 0:
                st.write("The price rose and your tests held. This fits your reason, but does not prove it caused the rise.")
            elif broke:
                st.write("The price did not rise and part of your reason broke. Ask why you still hold it.")
            else:
                st.write("Your tests held but the price did not rise. Check what else the market is worried about.")
        st.caption(f"Source: Yahoo Finance, yearly report to {current['report']} and share prices.")
    except (KeyError, ValueError, TypeError, AssertionError):
        st.error("This does not look like a locked thesis file.")


for tab, step in zip(st.tabs(["1. Challenge it", "2. Lock it", "3. Check back"]), [challenge, lock, check_back]):
    with tab:
        step()

st.divider()
st.caption("For learning only, not investment advice.")

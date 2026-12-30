import streamlit as st
from knowledge.layout import brief, tally
from knowledge.companies import is_financial, pick
import yfinance as yf

st.set_page_config(page_title="The Cross-Examination", layout="wide")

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

st.title("The Cross-Examination")
st.caption("Tell us why you like it. We look for evidence against you.")

brief('Does the evidence support your reason?',
      'It is easy to notice only the facts that agree with you.',
      'For each cross, find out whether the cause is temporary.')

COMPANIES = ["TCS", "INFY", "HCLTECH", "WIPRO", "TECHM",
             "LTM", "PERSISTENT", "COFORGE", "MPHASIS", "OFSS"]

symbol = pick()
reasons = st.multiselect(
    "Why do you like it?",
    ["It looks cheap", "It is growing fast", "It is a strong business",
     "It has little debt", "Its profit turns into cash", "The share price has been rising"],
)
own_words = st.text_area("In your own words (for your notes; it is not analysed or saved)")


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


if not reasons:
    st.info("Choose at least one reason.")
    st.stop()

try:
    with st.spinner("Gathering evidence..."):
        income, balance, cash, prices, value, rate = load(symbol)
except Exception:
    st.error("The data is not available right now. Please try again later.")
    st.stop()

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
    results = checks[reason]
    against = [r for r in results if r[0] == "against"]
    with st.container(border=True):
        st.subheader(reason)
        if against:
            st.caption(f"EVIDENCE AGAINST YOU: {len(against)}")
        elif any(r[0] == "missing" for r in results):
            st.caption("NOT FULLY TESTED: SOME DATA IS MISSING")
        else:
            st.caption("YOUR REASON SURVIVED THESE CHECKS")
        for status, text, source in results:
            mark = {"against": "✕", "clear": "✓", "missing": "–"}[status]
            st.markdown(f"**{mark}**  {text}")
            st.caption(f"Source: {source}")

MUST_BE_TRUE = {
    "It looks cheap": "Profit must grow enough that the low price turns out to be a mistake.",
    "It is growing fast": "Growth must speed up, and you should know what will drive it.",
    "It is a strong business": "The weak figure must be temporary, with a reason you can name.",
    "It has little debt": "The company must be able to pay its bills comfortably.",
    "Its profit turns into cash": "The missing cash must arrive in later years.",
    "The share price has been rising": "The business, not just the mood, must justify the price.",
}
doubts = [r for r in reasons if any(c[0] == "against" for c in checks[r])]
if doubts:
    st.subheader("For you to be right")
    for reason in doubts:
        st.markdown(f"- **{reason}:** {MUST_BE_TRUE[reason]}")

st.divider()
st.caption("Limits are our own simple screening rules. Surviving them does not make a stock good. "
           "For learning only, not investment advice.")

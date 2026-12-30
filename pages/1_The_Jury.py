import pandas as pd
import streamlit as st
from knowledge.layout import brief, tally
from knowledge.companies import is_financial, names, pick
import yfinance as yf

st.set_page_config(page_title="The Council", layout="wide")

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
st.title("The Council")
st.caption("Great investing minds, one set of facts. No advice.")

brief('Would different styles of investor like the same company?',
      'Each style protects against a different mistake: overpaying, weak business or no growth.',
      'Find the rule that failed and ask why.')

mine = pick("Your company")
others = st.multiselect(
    "Compare with (up to 6)", [s for s in names() if s != mine],
    default=[s for s in ["TCS", "INFY", "HCLTECH"] if s != mine],
    max_selections=6, format_func=names().get)
COMPANIES = [mine] + others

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
    "Rakesh Jhunjhunwala: growth with quality": [
        ("Profit growth %", ">=", 12, "Profit has been growing by at least 12 in every 100 each year."),
        ("ROE %", ">=", 15, "Owners' money is used well."),
        ("Debt to equity", "<=", 0.5, "It borrows little."),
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
    profit_growth = None
    if "Net Income" in income.index:
        years = income.loc["Net Income"].dropna()
        if len(years) >= 3 and years.iloc[0] > 0 and years.iloc[-1] > 0:
            growth = (years.iloc[0] / years.iloc[-1]) ** (1 / (len(years) - 1)) - 1
            profit_growth = growth * 100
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
        "Profit growth %": profit_growth,
        "1-year price change %": float((prices.iloc[-1] / prices.iloc[0] - 1) * 100),
    }


def check(x, sign, limit):
    if x is None or pd.isna(x):
        return "No data"
    passed = x <= limit if sign == "<=" else x >= limit if sign == ">=" else x > limit
    return "Pass" if passed else "Fail"


DOTS = {"Pass": "●", "Fail": "○", "No data": "–"}


def show(x, sign, limit):
    result = check(x, sign, limit)
    if result == "No data":
        return "–"
    number = "shrinking" if x == float("inf") else f"{x:,.0f}" if abs(x) >= 100 else f"{x:.2f}"
    return ("✓  " if result == "Pass" else "✕  ") + number


data = {}
with st.spinner("The council is reading the reports..."):
    for symbol in COMPANIES:
        try:
            data[symbol] = facts(symbol)
        except Exception:
            st.caption(f"{symbol}: data not available right now.")

for symbol, f in data.items():
    if is_financial(symbol):
        f.update({"Debt to equity": None, "Current ratio": None, "Spare cash (crore)": None})
        st.caption(f"{symbol} is a financial company: debt and cash rules do not apply.")

if not data:
    st.stop()

if mine in data:
    results = [check(data[mine][m], s, l) for rules in RULES.values() for m, s, l, _ in rules]
    st.caption(f"Rule checks for {mine} (a repeated rule counts once for each investor)")
    tally(st.empty(), results.count("Pass"), results.count("Fail"), results.count("No data"))

st.subheader("Scoreboard")
st.caption("One dot per rule.  ● passed   ○ failed   – no data")
board = []
for symbol, f in data.items():
    row = {"Company": symbol}
    for investor, rules in RULES.items():
        row[investor.split(":")[0]] = "  ".join(DOTS[check(f[m], s, l)] for m, s, l, _ in rules)
    row["1-year price change %"] = round(f["1-year price change %"], 1)
    board.append(row)
st.dataframe(pd.DataFrame(board), hide_index=True, width="stretch")

tabs = st.tabs([name.split(":")[0] for name in RULES])
for tab, (investor, rules) in zip(tabs, RULES.items()):
    with tab:
        st.subheader(investor)
        for metric, sign, limit, words in rules:
            st.markdown(f"**{metric} {sign} {limit}**: {words}")
        table = [{"Company": s, **{m: show(f[m], sg, l) for m, sg, l, _ in rules}}
                 for s, f in data.items()]
        st.dataframe(pd.DataFrame(table), hide_index=True, width="stretch")

st.subheader("Compare with peers")
chosen = st.selectbox("Company to compare", list(data))
for column, (metric, low_first, label) in zip(st.columns(3), [
        ("P/E", True, "P/E (1 = lowest)"),
        ("ROE %", False, "ROE (1 = highest)"),
        ("Profit growth %", False, "Profit growth (1 = fastest)")]):
    values = pd.Series({s: f[metric] for s, f in data.items()}, dtype=float)
    if metric == "P/E":
        values = values[values > 0]
    values = values.dropna()
    if chosen in values:
        rank = int(values.rank(ascending=low_first, method="min")[chosen])
        column.metric(label, f"{rank} of {len(values)}", f"{values[chosen]:.1f}", delta_color="off")
    else:
        column.metric(label, "No data")

st.subheader("Where they disagree")
st.caption("Same company, same numbers, different answers. Only investors with all their data are compared.")
differences = []
for symbol, f in data.items():
    scores = {}
    for investor, rules in RULES.items():
        results = [(m, check(f[m], s, l)) for m, s, l, _ in rules]
        if all(r != "No data" for _, r in results):
            fails = [m for m, r in results if r == "Fail"]
            scores[investor.split(":")[0]] = (1 - len(fails) / len(rules), fails)
    if len(scores) < 2:
        continue
    best = max(scores, key=lambda n: scores[n][0])
    worst = min(scores, key=lambda n: scores[n][0])
    if scores[best][0] - scores[worst][0] >= 0.5:
        differences.append({
            "Company": symbol,
            "Likes it more": f"{best} ({scores[best][0]:.0%} of rules pass)",
            "Likes it less": f"{worst} ({scores[worst][0]:.0%} of rules pass)",
            "Why": "Fails: " + ", ".join(scores[worst][1]),
        })
if differences:
    columns = st.columns(2)
    for i, item in enumerate(differences):
        with columns[i % 2].container(border=True):
            st.subheader(item["Company"])
            best = item["Likes it more"].split(" (")[0]
            worst = item["Likes it less"].split(" (")[0]
            st.markdown(f"**{best}** is kinder than **{worst}**")
            st.caption(item["Why"])
else:
    st.info("No big disagreement found with the data available.")

st.caption("Source: Yahoo Finance annual reports and market data. Rule limits are our own simplified "
           "versions of each investor's ideas, not their official formulas.")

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

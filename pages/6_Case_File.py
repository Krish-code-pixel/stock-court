import html
from datetime import date

import pandas as pd
import streamlit as st
from knowledge.layout import brief
from knowledge.companies import pick
import yfinance as yf

st.set_page_config(page_title="The Case File", layout="wide")

for path, label in [
    ("pages/0_Start_Here.py", "Start Here"), ("app.py", "The Dossier"),
    ("pages/1_The_Jury.py", "The Council"),
    ("pages/2_Promise_Tracker.py", "The Record"),
    ("pages/3_Thesis_Killer.py", "The Cross-Examination"),
    ("pages/4_Sealed_Verdict.py", "The Sealed Verdict"),
    ("pages/5_IPO_Report_Card.py", "The Debut"),
    ("pages/7_Forensic_Lab.py", "The Forensic Lab"),
    ("pages/8_Market_Map.py", "The Atlas"), ("pages/9_Multibaggers.py", "The Multipliers"),
    ("pages/6_Case_File.py", "The Case File"),
]:
    st.sidebar.page_link(path, label=label)

# Our own rough screening limits: (highest P/E, lowest ROE %, highest debt to equity)
RULES = {
    "Technology": (35, 18, 0.5),
    "Consumer Defensive": (50, 18, 0.8),
    "Consumer Cyclical": (40, 14, 1.0),
    "Healthcare": (40, 14, 0.8),
    "Industrials": (35, 14, 1.0),
    "Basic Materials": (20, 12, 1.0),
    "Energy": (18, 12, 1.2),
    "Utilities": (20, 11, 2.0),
    "Real Estate": (35, 10, 1.2),
    "Communication Services": (35, 12, 1.5),
}
DEFAULT_RULE = (30, 14, 1.0)
YAHOO = "Yahoo Finance"


@st.cache_data
def names():
    listed = pd.read_csv("data/nse_companies.csv")
    listed.columns = listed.columns.str.strip()
    return {s: f"{n} ({s})" for s, n in zip(listed["SYMBOL"], listed["NAME OF COMPANY"])}


@st.cache_data(ttl=3600, show_spinner=False)
def load(symbol):
    stock = yf.Ticker(symbol + ".NS")
    prices = stock.history(period="1y")["Close"].dropna()
    income, balance, cash = stock.income_stmt, stock.balance_sheet, stock.cashflow
    if prices.empty or income.empty or balance.empty:
        raise ValueError("Yahoo did not send enough data.")
    info = stock.info
    value = info.get("marketCap") or stock.fast_info["marketCap"]
    rate = 1.0
    if info.get("financialCurrency") == "USD":
        rate = float(yf.Ticker("INR=X").history(period="5d")["Close"].dropna().iloc[-1])
    return prices, income, balance, cash, info.get("sector"), value, rate


def series(table, row):
    try:
        return table.loc[row].dropna().sort_index()
    except KeyError:
        return pd.Series(dtype=float)


def latest(table, row):
    values = series(table, row)
    return (float(values.iloc[-1]), f"year to {values.index[-1]:%b %Y}") if len(values) else (None, None)


def growth(table, row):
    v = series(table, row)
    if len(v) < 3 or v.iloc[0] <= 0 or v.iloc[-1] <= 0:
        return None, None
    years = (v.index[-1] - v.index[0]).days / 365.25
    rate = ((v.iloc[-1] / v.iloc[0]) ** (1 / years) - 1) * 100
    return float(rate), f"{v.index[0]:%b %Y} to {v.index[-1]:%b %Y}"


def divide(a, b, scale=1):
    return None if a is None or b is None or b <= 0 else a / b * scale


def implied_growth(value, spare):
    """Reverse DCF: 10 years, 12% required return, 5% afterwards."""
    def worth(g):
        cash, total = spare, 0
        for year in range(1, 11):
            cash *= 1 + g
            total += cash / 1.12 ** year
        return total + cash * 1.05 / 0.07 / 1.12 ** 10

    low, high = -0.30, 0.50
    if not value or spare is None or spare <= 0 or not worth(low) <= value <= worth(high):
        return None
    for _ in range(60):
        mid = (low + high) / 2
        low, high = (low, mid) if worth(mid) > value else (mid, high)
    return mid * 100


def study(symbol):
    prices, income, balance, cash, sector, value, rate = load(symbol)
    bank = sector == "Financial Services"
    profit, p_date = latest(income, "Net Income")
    equity, e_date = latest(balance, "Stockholders Equity")
    facts = {}

    def add(name, number, period, source=YAHOO + " annual report"):
        facts[name] = (number, period if number is not None else None, source)

    today = f"{prices.index[-1]:%d %b %Y}"
    add("Share price (₹)", float(prices.iloc[-1]), today, YAHOO + " prices")
    add("P/E", divide(value, None if profit is None else profit * rate), f"{today}; profit {p_date}")
    add("P/B", divide(value, None if equity is None else equity * rate), f"{today}; books {e_date}")
    add("ROE %", divide(profit, equity, 100), p_date)
    add("Sales growth % a year", *growth(income, "Total Revenue"))
    add("Profit growth % a year", *growth(income, "Net Income"))
    if bank:
        assets = latest(balance, "Total Assets")[0]
        add("Return on assets %", divide(profit, assets, 100), p_date)
        add("Equity to assets %", divide(equity, assets, 100), e_date)
    else:
        debt, d_date = latest(balance, "Total Debt")
        add("Debt to equity", divide(debt, equity), d_date)
        add("Cash per 1 of profit", divide(latest(cash, "Operating Cash Flow")[0], profit), p_date)
        spare, s_date = latest(cash, "Free Cash Flow")
        needed = implied_growth(value, None if spare is None else spare * rate)
        add("Growth the price expects %", needed, s_date, "Our reverse DCF on Yahoo data")
    return sector, bank, facts


def judge(sector, bank, facts):
    """Returns (red flags, what must be true, checks that could not run)."""
    pe_max, roe_min, de_max = RULES.get(sector, DEFAULT_RULE)
    checks = [
        ("ROE %", lambda x: x < (12 if bank else roe_min), f"ROE is below {12 if bank else roe_min}%",
         "The company must earn more on its owners' money."),
        ("Profit growth % a year", lambda x: x < 8, "Profit grew under 8% a year", "Profit growth must speed up."),
    ]
    if bank:
        checks += [
            ("P/B", lambda x: x > 3, "P/B is above 3", "Returns must stay high enough to justify the price."),
            ("Return on assets %", lambda x: x < 1, "Return on assets is below 1%", "Its lending must become more profitable."),
        ]
    else:
        checks += [
            ("P/E", lambda x: x > pe_max, f"P/E is above {pe_max}", "Profit must grow enough to justify the price."),
            ("Debt to equity", lambda x: x > de_max, f"Debt to equity is above {de_max}", "It must repay its borrowing comfortably."),
            ("Cash per 1 of profit", lambda x: x < 0.8, "Less than 0.80 of cash per 1 of profit", "The missing cash must arrive."),
        ]
    flags, must, missing = [], [], []
    for name, bad, flag, need in checks:
        number = facts[name][0]
        if number is None:
            missing.append(name)
        elif bad(number):
            flags.append(f"{flag} (it is {number:.2f})")
            must.append(need)
    return flags, must, missing


def verdict(flags, missing):
    if len(flags) >= 3:
        return "Serious questions to answer"
    if flags:
        return "Some questions to answer"
    return "Not enough data for a verdict" if missing else "No red flags from these checks"


def show(number):
    return "Missing" if number is None else f"{number:,.2f}"


def get(symbol):
    try:
        return study(symbol)
    except Exception as error:
        st.error(f"{symbol}: data is not available right now. {error}")
        return None


def case_page(title, verdict_text, flags, must, missing, rows):
    def items(values):
        return "".join(f"<li>{html.escape(v)}</li>" for v in values) or "<li>None</li>"

    table = pd.DataFrame(rows).to_html(index=False, border=0)
    return f"""<!doctype html><meta charset="utf-8"><title>{html.escape(title)}</title>
<style>body{{font:14px sans-serif;max-width:800px;margin:24px auto}}td,th{{padding:4px 8px;border-bottom:1px solid #ccc;text-align:left}}</style>
<h1>Aurum Ledger: {html.escape(title)}</h1><h2>{verdict_text}</h2>
<h3>Red flags</h3><ul>{items(flags)}</ul><h3>What must be true</h3><ul>{items(must)}</ul>
<h3>Could not check</h3><ul>{items(missing)}</ul><h3>Evidence</h3>{table}
<p>Made {date.today():%d %b %Y}. Our own screening rules, not investment advice. Check figures against company filings.</p>"""


st.title("The Case File")
st.caption("One company, one page, every number labelled.")

brief('What would have to be true about this company?',
      'Seeing the facts on one page shows what is strong, weak or missing.',
      'Verify the important numbers in the annual report.')
symbols = list(names())
case_tab, compare_tab = st.tabs(["Case file", "Compare two"])

with case_tab:
    symbol = pick()
    result = get(symbol)
    if result:
        sector, bank, facts = result
        flags, must, missing = judge(sector, bank, facts)
        st.subheader(verdict(flags, missing))
        st.caption(f"Sector: {sector or 'unknown, general limits used'}")
        for flag in flags:
            st.warning(flag)
        if must:
            st.markdown("**What must be true**\n" + "".join(f"\n- {m}" for m in dict.fromkeys(must)))
        if missing:
            st.info("Could not check: " + ", ".join(missing))
        rows = [{"Measure": n, "Value": show(v), "Period": p or "Missing", "Source": s}
                for n, (v, p, s) in facts.items()]
        if bank:
            st.markdown("**Bank checks** (copy these from the latest annual report; Yahoo does not supply them)")
            npa = st.number_input("Gross NPA %: loans that are not being repaid", 0.0, 100.0, None, key=f"npa_{symbol}")
            car = st.number_input("Capital adequacy %: cushion against losses", 0.0, 100.0, None, key=f"car_{symbol}")
            for name, number in [("Gross NPA %", npa), ("Capital adequacy %", car)]:
                rows.append({"Measure": name, "Value": show(number), "Period": "As typed" if number is not None else "Missing",
                             "Source": "Entered by user, not verified"})
                if number is None:
                    missing.append(name)
        st.dataframe(rows, hide_index=True, width="stretch")
        st.download_button(
            "Download the case file",
            case_page(names()[symbol], verdict(flags, missing), flags, list(dict.fromkeys(must)), missing, rows),
            file_name=f"case_{symbol}.html", mime="text/html")

with compare_tab:
    left, right = st.columns(2)
    first = left.selectbox("First", symbols, index=symbols.index("TCS"), format_func=names().get, key="first")
    second = right.selectbox("Second", symbols, index=symbols.index("INFY"), format_func=names().get, key="second")
    if first == second:
        st.info("Choose two different companies.")
    else:
        a, b = get(first), get(second)
        if a and b:
            if a[0] != b[0]:
                st.warning("These are in different sectors, so compare with care.")
            lower_is_better = {"P/E", "P/B", "Debt to equity", "Growth the price expects %"}
            table = []
            for name in [n for n in a[2] if n in b[2]]:
                x, y = a[2][name][0], b[2][name][0]
                edge = "–"
                negative = name in {"P/E", "P/B"} and x is not None and y is not None and min(x, y) <= 0
                if name != "Share price (₹)" and x is not None and y is not None and x != y and not negative:
                    edge = first if (x < y) == (name in lower_is_better) else second
                table.append({"Measure": name, first: show(x), second: show(y), "Looks better": edge})
            st.dataframe(table, hide_index=True, width="stretch")
            for symbol_, (sector_, bank_, facts_) in [(first, a), (second, b)]:
                found, _, gaps = judge(sector_, bank_, facts_)
                st.markdown(f"**{symbol_}:** {verdict(found, gaps)} ({len(found)} red flags)")

st.divider()
st.caption("Limits are our own simple screening rules. For learning only, not investment advice.")

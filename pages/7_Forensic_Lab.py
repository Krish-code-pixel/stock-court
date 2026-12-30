import numpy as np
import pandas as pd
import streamlit as st
from knowledge.layout import brief, tally
from knowledge.companies import pick
import yfinance as yf

st.set_page_config(page_title="The Forensic Lab", layout="wide")
np.seterr(all="ignore")

for path, label in [
    ("pages/0_Start_Here.py", "Start Here"), ("app.py", "The Dossier"), ("pages/1_The_Jury.py", "The Council"),
    ("pages/2_Promise_Tracker.py", "The Record"), ("pages/3_Thesis_Killer.py", "The Cross-Examination"),
    ("pages/4_Sealed_Verdict.py", "The Sealed Verdict"), ("pages/5_IPO_Report_Card.py", "The Debut"),
    ("pages/6_Case_File.py", "The Case File"), ("pages/7_Forensic_Lab.py", "The Forensic Lab"),
    ("pages/8_Market_Map.py", "The Atlas"), ("pages/9_Multibaggers.py", "The Multipliers"),
]:
    if __import__("os").path.exists(path): st.sidebar.page_link(path, label=label)


@st.cache_data
def names():
    listed = pd.read_csv("data/nse_companies.csv")
    listed.columns = listed.columns.str.strip()
    return {s: f"{n} ({s})" for s, n in zip(listed["SYMBOL"], listed["NAME OF COMPANY"])}


@st.cache_data(ttl=3600, show_spinner=False)
def load(symbol):
    stock = yf.Ticker(symbol + ".NS")
    prices = stock.history(period="5y")["Close"].dropna()
    reports = (stock.income_stmt, stock.balance_sheet, stock.cashflow)
    if prices.empty or any(r.empty for r in reports):
        raise ValueError("Yahoo did not send enough data.")
    info = stock.info
    value = info.get("marketCap") or stock.fast_info["marketCap"]
    if info.get("financialCurrency") == "USD":
        value /= float(yf.Ticker("INR=X").history(period="5d")["Close"].dropna().iloc[-1])
    return prices, reports, info.get("sector"), info.get("beta"), float(value)


st.title("The Forensic Lab")
st.caption("Analyst-grade tests, explained in plain English. The working is always shown.")

brief('What do deeper tests reveal?',
      'A company can look fine on simple numbers and still hide weak spots.',
      'Open the working and check the inputs.')

symbols = list(names())
symbol = pick()
try:
    prices, (income, balance, cash), sector, beta, market = load(symbol)
except Exception as error:
    st.error(f"Data is not available right now. {error}")
    st.stop()

dates = sorted(set(income.columns) & set(balance.columns) & set(cash.columns))
if len(dates) < 2:
    st.error("Two matching yearly reports are needed.")
    st.stop()


def v(table, row, back=0):
    """Value from the latest report (back=0) or the one before (back=1). Missing is nan."""
    try:
        return np.float64(table.loc[row, dates[-1 - back]])
    except (KeyError, TypeError, ValueError):
        return np.float64("nan")


def ok(x):
    return bool(np.isfinite(x))


def fmt(x, unit=""):
    if not ok(x):
        return "Missing"
    if abs(x) >= 100000:
        return f"{x / 10000000:,.2f} crore"
    return f"{x:,.2f}{unit}"


def working(formula, inputs, limit):
    with st.expander("Show the working"):
        st.code(formula, language=None)
        st.dataframe([{"Input": k, "Value": fmt(x)} for k, x in inputs.items()], hide_index=True, width="stretch")
        st.caption(f"Source: Yahoo Finance annual reports, latest year ending {dates[-1]:%b %Y}. What this cannot tell you: {limit}")


bank = sector == "Financial Services"
if bank:
    st.warning("Banks, insurers and lenders use money differently, so only the price risk test applies.")

summary = st.empty()
tabs = st.tabs(["Return vs cost", "Strength (F)", "Distress (Z)", "Accounts (M)", "10,000 futures", "Price risk"])

SIMPLE = [
    ("Does the business earn more than its money costs?",
     "You borrow 100 rupees and must pay back 10 extra. Your lemonade stall needs to earn more than 10.",
     "A company that earns less than its money costs can grow and still make owners poorer.",
     "Has it stayed above the cost for many years?"),
    ("Is the company getting stronger or weaker?",
     "A school report card with nine small tests, compared with last year.",
     "A cheap share of a weakening business can stay cheap or fall more.",
     "Which tests failed, and why?"),
    ("Could the company run into money trouble?",
     "Like checking if a child has enough pocket money saved to pay what they owe.",
     "If a company cannot pay its bills, owners are paid last and can lose a lot.",
     "How much debt is due soon?"),
    ("Do the accounts need a closer look?",
     "If you say you sold lots of lemonade but your money box is empty, someone should ask why.",
     "Every other number depends on the accounts being reliable.",
     "Read the auditor's remarks and see if customers are paying."),
    ("In how many possible futures is today's price worth it?",
     "Guess the weather 10,000 times, then count the sunny days.",
     "A price that works only in very happy futures leaves little room for mistakes.",
     "Are your growth guesses believable?"),
    ("How badly has the price fallen before?",
     "Before a roller coaster ride, you check how big the drop is.",
     "It shows whether you could stay calm, or would need to sell during a fall.",
     "Could you wait if it fell that much again?"),
]
for tab, (question, example, matters, check) in zip(tabs, SIMPLE):
    with tab:
        with st.container(border=True):
            st.subheader(question)
            st.write(example)
            st.markdown(f"**Why it matters:** {matters}")
            st.markdown(f"**Check next:** {check}")

with st.expander("Words explained"):
    st.markdown("""
**ROIC**: what 100 rupees put into the business earns in a year.

**WACC**: what that 100 rupees costs, counting both loans and owners' money.

**EBIT**: profit before paying interest and tax.

**Spread**: ROIC minus WACC. Above zero means it earns more than the money costs.

**F-Score**: a nine-point report card. More points means more things improved or are healthy.

**Z-Score**: a money-trouble check. Higher is safer.

**M-Score**: a check for whether the accounts need a closer look. It does not prove cheating.

**Free cash flow**: spare money left after paying for what the business needs.

**Working capital**: things usable within a year, minus bills due within a year.

**Retained earnings**: past profits kept in the business.

**Liabilities**: everything the company has to pay others.

**Crore**: 1,00,00,000, or one hundred lakh.

**Profit**: money left after paying costs.

**Cash**: real money that came in.

**Debt**: money borrowed that must be returned.

**Equity**: the owners' share after debts are taken away.

**Assets**: everything the company has.

**Beta**: how strongly the share tends to move when the market moves.
""")


if not bank:
    with tabs[0]:
        rf = st.slider("Safe return, government bond (%)", 5.0, 9.0, 7.0, 0.25)
        premium = st.slider("Extra return for owning shares (%)", 4.0, 9.0, 6.0, 0.25)
        borrow = st.slider("Cost of borrowing (%)", 6.0, 14.0, 9.0, 0.25)
        ebit, debt, equity = v(income, "EBIT"), v(balance, "Total Debt"), v(balance, "Stockholders Equity")
        spare_cash = v(balance, "Cash And Cash Equivalents")
        tax = v(income, "Tax Rate For Calcs")
        tax = tax if ok(tax) else 0.25
        invested = debt + equity - spare_cash
        roic = ebit * (1 - tax) / invested * 100 if invested > 0 else np.float64("nan")
        b = beta if beta is not None else 1.0
        wacc = (market * (rf + b * premium) + debt * borrow * (1 - tax)) / (market + debt)
        if ok(roic) and ok(wacc):
            st.subheader(f"It earns ₹{roic:,.0f} a year on every ₹100 put to work. That money costs about ₹{wacc:,.0f}.")
            (st.success if roic > wacc else st.warning)(f"Spread: {roic - wacc:+.1f} points")
        else:
            st.info("Not enough data for this test.")
        working("ROIC = EBIT x (1 - tax) / (debt + equity - cash)\nWACC = weighted cost of shares and debt\nCost of shares = safe return + beta x extra return",
                {"EBIT": ebit, "Tax rate": tax, "Debt": debt, "Equity": equity, "Cash": spare_cash,
                 "Beta (1.0 if Yahoo has none)": b, "ROIC %": roic, "WACC %": wacc},
                "cash-rich firms can show very high ROIC, and WACC rests on your assumptions.")

    with tabs[1]:
        def year(back):
            assets = v(balance, "Total Assets", back)
            sales = v(income, "Total Revenue", back)
            return {
                "roa": v(income, "Net Income", back) / assets,
                "debt": v(balance, "Long Term Debt", back) / assets,
                "current": v(balance, "Current Assets", back) / v(balance, "Current Liabilities", back),
                "shares": v(balance, "Ordinary Shares Number", back),
                "margin": v(income, "Gross Profit", back) / sales,
                "turnover": sales / assets,
            }

        now, old = year(0), year(1)
        cfo, profit = v(cash, "Operating Cash Flow"), v(income, "Net Income")
        tests = [
            ("It made a profit", now["roa"], 0, now["roa"] > 0),
            ("Daily work brought in cash", cfo, 0, cfo > 0),
            ("Profit on assets improved", now["roa"], old["roa"], now["roa"] > old["roa"]),
            ("Cash was more than profit", cfo, profit, cfo > profit),
            ("Long-term debt did not rise", now["debt"], old["debt"], now["debt"] <= old["debt"]),
            ("Short-term safety improved", now["current"], old["current"], now["current"] > old["current"]),
            ("No new shares diluted owners", now["shares"], old["shares"], now["shares"] <= old["shares"]),
            ("Kept more from each sale", now["margin"], old["margin"], now["margin"] > old["margin"]),
            ("Used assets better", now["turnover"], old["turnover"], now["turnover"] > old["turnover"]),
        ]
        usable = [t for t in tests if ok(t[1]) and ok(t[2])]
        st.subheader(f"Passed {sum(bool(t[3]) for t in usable)} of {len(usable)} strength tests")
        if len(usable) < 9:
            st.info(f"{9 - len(usable)} tests had missing data, so this is not a full F-Score.")
        for name, a, b_, passed in tests:
            mark = "–" if not (ok(a) and ok(b_)) else "✓" if passed else "✕"
            st.write(f"{mark}  {name}")
        st.caption("Piotroski F-Score: one point per test. Year-end assets are used. It measures direction, not price.")

    with tabs[2]:
        assets = v(balance, "Total Assets")
        x = {
            "X1 working capital / assets": (v(balance, "Current Assets") - v(balance, "Current Liabilities")) / assets,
            "X2 retained earnings / assets": v(balance, "Retained Earnings") / assets,
            "X3 EBIT / assets": v(income, "EBIT") / assets,
            "X4 equity / liabilities": v(balance, "Stockholders Equity") / v(balance, "Total Liabilities Net Minority Interest"),
        }
        z = sum(w * n for w, n in zip([6.56, 3.26, 6.72, 1.05], x.values()))
        if not ok(z):
            st.info("Not enough data for this test.")
        elif z > 2.6:
            st.success(f"Z = {z:.2f}. Few signs of money trouble (safe zone, above 2.6).")
        elif z >= 1.1:
            st.warning(f"Z = {z:.2f}. Unclear (grey zone, 1.1 to 2.6).")
        else:
            st.error(f"Z = {z:.2f}. Signs of money stress (below 1.1).")
        working("Z'' = 6.56 X1 + 3.26 X2 + 6.72 X3 + 1.05 X4", x,
                "it is a statistical screen built mainly on non-Indian firms, not a prediction of bankruptcy.")

    with tabs[3]:
        def parts(back):
            sales, assets = v(income, "Total Revenue", back), v(balance, "Total Assets", back)
            ppe, dep = v(balance, "Net PPE", back), v(income, "Reconciled Depreciation", back)
            return {
                "receivables": v(balance, "Accounts Receivable", back) / sales,
                "margin": v(income, "Gross Profit", back) / sales,
                "quality": 1 - (v(balance, "Current Assets", back) + ppe) / assets,
                "sales": sales,
                "dep": dep / (dep + ppe),
                "sga": v(income, "Selling General And Administration", back) / sales,
                "leverage": (v(balance, "Long Term Debt", back) + v(balance, "Current Liabilities", back)) / assets,
            }

        t, p = parts(0), parts(1)
        m_in = {
            "DSRI (unpaid bills vs sales)": t["receivables"] / p["receivables"],
            "GMI (margin worsening)": p["margin"] / t["margin"],
            "AQI (softer assets)": t["quality"] / p["quality"],
            "SGI (sales growth)": t["sales"] / p["sales"],
            "DEPI (slower depreciation)": p["dep"] / t["dep"],
            "SGAI (overhead change)": t["sga"] / p["sga"],
            "TATA (profit not backed by cash)": (v(income, "Net Income") - v(cash, "Operating Cash Flow")) / v(balance, "Total Assets"),
            "LVGI (borrowing change)": t["leverage"] / p["leverage"],
        }
        m = -4.84 + sum(w * n for w, n in zip([0.920, 0.528, 0.404, 0.892, 0.115, -0.172, 4.679, -0.327], m_in.values()))
        if not ok(m):
            st.info("Cannot calculate: some inputs are missing. We do not guess them.")
        elif m > -1.78:
            st.warning(f"M = {m:.2f}. Above -1.78: the accounts deserve a closer look. This is not proof of anything.")
        else:
            st.success(f"M = {m:.2f}. This screen did not raise a flag. That does not certify the accounts.")
        working("M = -4.84 + 0.920 DSRI + 0.528 GMI + 0.404 AQI + 0.892 SGI\n    + 0.115 DEPI - 0.172 SGAI + 4.679 TATA - 0.327 LVGI", m_in,
                "fast growth or acquisitions can trigger it with nothing wrong.")

    with tabs[4]:
        spare = v(cash, "Free Cash Flow")
        if not spare > 0:
            st.info("This needs positive spare cash in the latest year.")
        else:
            past = (v(income, "Total Revenue") / v(income, "Total Revenue", 1) - 1) * 100
            start = int(round(float(np.clip(past, 0, 15)))) if ok(past) else 8
            mean = st.slider("Typical yearly cash growth (%)", -5, 25, start, key=f"mean_{symbol}")
            spread = st.slider("How uncertain is growth? (points)", 1, 10, 4)
            need = st.slider("Yearly return you want (%)", 10, 16, 12)
            rng = np.random.default_rng(7)
            n = 10_000
            g = rng.normal(mean, spread, n) / 100
            r = rng.uniform(need - 1.5, need + 1.5, n) / 100
            end = rng.uniform(4, 6, n) / 100
            years = np.arange(1, 11)
            flows = spare * (1 + g[:, None]) ** years
            worth = (flows / (1 + r[:, None]) ** years).sum(1) + flows[:, -1] * (1 + end) / (r - end) / (1 + r) ** 10
            hit = (worth >= market).mean() * 100
            price = prices.iloc[-1]
            per_share = price * worth / market
            st.subheader(f"Today's price was justified in {hit:.0f} out of 100 simulated futures.")
            a, b_, c = st.columns(3)
            for col, label, q in [(a, "Gloomy (1 in 10 lower)", 10), (b_, "Middle", 50), (c, "Bright (1 in 10 higher)", 90)]:
                col.metric(label, f"₹{np.percentile(per_share, q):,.0f}")
            counts, edges = np.histogram(per_share, bins=30, range=(0, np.percentile(per_share, 98)))
            st.bar_chart(pd.DataFrame({"Value per share (₹)": edges[:-1].round(), "Futures": counts}),
                         x="Value per share (₹)", y="Futures")
            st.caption(f"Today's price: ₹{price:,.0f}. 10 years of cash flow, growth drawn from a normal curve, "
                       "return ±1.5 points, later growth 4% to 6%. These are your assumptions, not probabilities of real events.")

with tabs[5]:
    daily = prices.pct_change().dropna()
    fall = (prices / prices.cummax() - 1) * 100
    month = (prices.resample("ME").last().pct_change() * 100).min()
    a, b_, c = st.columns(3)
    a.metric("Biggest fall from a peak", f"{fall.min():.0f}%")
    b_.metric("Typical yearly swing", f"{daily.std() * np.sqrt(252) * 100:.0f}%")
    c.metric("Worst month", f"{month:.0f}%")
    st.write(f"At its worst, ₹100 put in at a peak became ₹{100 + fall.min():.0f}.")
    st.line_chart(fall)
    st.caption("Up to five years of Yahoo Finance prices. Past falls do not limit future falls.")

if not bank:
    g = globals()
    checks = []
    for names_, rule in [(("roic", "wacc"), lambda a, b: a > b), (("z",), lambda a: a > 2.6), (("m",), lambda a: a <= -1.78)]:
        values = [g.get(n) for n in names_]
        known = all(x is not None and np.isfinite(x) for x in values)
        checks.append(bool(rule(*values)) if known else None)
    tally(summary, checks.count(True), checks.count(False), checks.count(None))

st.divider()
st.caption("For learning only, not investment advice.")

import numpy as np
import pandas as pd
import streamlit as st
from knowledge.layout import brief, tally
from knowledge.companies import pick
import yfinance as yf

st.set_page_config(page_title="The Forensic Lab", layout="wide")
from knowledge.layout import nav
nav()
np.seterr(all="ignore")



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


st.title('The Forensic Lab · Health and risk')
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


# ---------- Are profits real? (moved from The Dossier) ----------
from knowledge.earnings_quality import earnings_quality_report

# ---------- 4. Currency and number formatting ----------

@st.cache_data(ttl=86400, show_spinner=False)
def usd_to_inr():
    rates = yf.Ticker("INR=X").history(period="5d")["Close"].dropna()

    if rates.empty:
        raise ValueError("USD to INR exchange rate is unavailable.")

    return float(rates.iloc[-1])


def convert_to_inr(value, currency="INR"):
    if value is None or pd.isna(value):
        return None

    value = float(value)

    if currency == "USD":
        return value * usd_to_inr()

    return value


def format_indian_number(value, decimals=2):
    try:
        if pd.isna(value):
            return "—"

        value = float(value)
        sign = "-" if value < 0 else ""
        number = f"{abs(value):.{decimals}f}"

        whole, separator, fraction = number.partition(".")

        if len(whole) > 3:
            last_three = whole[-3:]
            remaining = whole[:-3]

            groups = []
            while len(remaining) > 2:
                groups.insert(0, remaining[-2:])
                remaining = remaining[:-2]

            if remaining:
                groups.insert(0, remaining)

            whole = ",".join(groups) + "," + last_three

        if decimals > 0:
            return f"{sign}{whole}.{fraction}"

        return f"{sign}{whole}"

    except (ValueError, TypeError):
        return str(value)


def format_rupees(value, decimals=2):
    if value is None or pd.isna(value):
        return "Not available"

    return f"₹{format_indian_number(value, decimals)}"


def format_money(value, currency="INR"):
    """Display monetary amounts in ₹ crore."""

    if value is None or pd.isna(value):
        return "Not available"

    rupees = convert_to_inr(value, currency)

    if rupees is None:
        return "Not available"

    crore = rupees / 10_000_000

    return f"₹{format_indian_number(crore)} crore"


def format_earnings_table(table, monetary_columns, currency):
    """Display Earnings Quality monetary figures in ₹ crore."""

    display_table = table.copy()

    for column in display_table.columns:
        if column in monetary_columns:
            display_table[column] = display_table[column].apply(
                lambda value: format_money(value, currency)
            )

        elif pd.api.types.is_numeric_dtype(display_table[column]):
            display_table[column] = display_table[column].apply(
                lambda value: format_indian_number(value)
                if pd.notna(value)
                else "Not available"
            )

    return display_table


if not bank:
    try:
        financial_currency = yf.Ticker(symbol + ".NS").info.get("financialCurrency")
    except Exception:
        financial_currency = None
    financial_currency = financial_currency or ("USD" if symbol == "INFY" else "INR")
    earnings_quality = earnings_quality_report(income, balance, cash)
    health_tab = st.container()
    with health_tab:
        st.divider()
        st.subheader("Earnings Quality Analysis")

        st.write(
            "Are the company's reported profits supported by actual cash, "
            "and are customer payments keeping pace with sales?"
        )

        cash_result = earnings_quality.get("cash_conversion")
        accruals_result = earnings_quality.get("accruals_ratio")
        receivables_result = earnings_quality.get("receivables_vs_revenue")
        coverage = earnings_quality.get("data_coverage", {})

        col1, col2, col3 = st.columns(3)

        with col1:
            value = (
                f"{format_indian_number(cash_result['cumulative_ratio'])}x"
                if cash_result else "Not available"
            )

            st.metric("Cumulative cash conversion", value)
            st.caption("Operating cash flow ÷ Net income")

        with col2:
            value = (
                f"{format_indian_number(accruals_result['average_ratio'] * 100)}%"
                if accruals_result else "Not available"
            )

            st.metric("Average accruals ratio", value)
            st.caption("(Net income − operating cash flow) ÷ average assets")

        with col3:
            years = coverage.get("receivables_vs_revenue_years", 0)

            st.metric(
                "Receivables analysis",
                f"{format_indian_number(years, 0)} years"
            )

            st.caption("Available historical comparison")

        st.divider()

        # Cash conversion
        st.markdown("### 1. Cash conversion")

        st.write(
            "This checks whether accounting profit is turning into cash "
            "from the company's normal business activities."
        )

        if cash_result and cash_result.get("annual_data") is not None:
            st.dataframe(
                format_earnings_table(
                    cash_result["annual_data"],
                    ["profit", "cash"],
                    financial_currency
                ),
                width="stretch"
            )

            st.caption(
                f"Historical coverage: "
                f"{coverage.get('cash_conversion_years', 0)} years."
            )

        else:
            st.info("Cash conversion data is unavailable.")

        # Accruals ratio
        st.markdown("### 2. Accruals ratio")

        st.write(
            "This compares reported profit with operating cash flow, "
            "relative to the company's average assets."
        )

        if accruals_result and accruals_result.get("annual_data") is not None:
            st.dataframe(
                format_earnings_table(
                    accruals_result["annual_data"],
                    ["profit", "cash", "average_assets", "accruals"],
                    financial_currency
                ),
                width="stretch"
            )

            st.caption(
                f"Historical coverage: "
                f"{coverage.get('accruals_ratio_years', 0)} years."
            )

        else:
            st.info("Accruals data is unavailable.")

        # Receivables versus revenue
        st.markdown("### 3. Receivables versus revenue")

        st.write(
            "This checks whether money customers owe the company is growing "
            "faster than the company's sales."
        )

        if receivables_result and receivables_result.get("annual_data") is not None:
            st.dataframe(
                format_earnings_table(
                    receivables_result["annual_data"],
                    ["revenue", "receivables"],
                    financial_currency
                ),
                width="stretch"
            )

            st.caption(
                f"Historical coverage: "
                f"{coverage.get('receivables_vs_revenue_years', 0)} years."
            )

        else:
            st.info("Receivables comparison data is unavailable.")

        with st.expander("How should we interpret these measurements?"):
            st.write(
                "**Cash conversion:** Consistently strong cash generation "
                "relative to profit can support confidence in earnings."
            )

            st.write(
                "**Accruals ratio:** A persistently high positive ratio can "
                "suggest that reported profit is not being matched by operating cash."
            )

            st.write(
                "**Receivables versus revenue:** Receivables growing faster "
                "than revenue may deserve investigation into customer collections "
                "and payment terms."
            )

            st.warning(
                "These are screening signals, not proof of manipulation or fraud. "
                "Business conditions, accounting policies and reporting data "
                "must be examined before drawing conclusions."
            )

        st.caption(
            "Source: Yahoo Finance annual financial statements. "
            "Each test uses its own available historical data. "
            "Missing years are not estimated or filled in. "
            "Monetary figures are displayed in ₹ crore."
        )


st.divider()
st.caption("For learning only, not investment advice.")

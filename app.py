import pandas as pd
import streamlit as st
import yfinance as yf
from knowledge.financial_dictionary import find_explanation
from knowledge.earnings_quality import (
    cash_conversion,
    accruals_ratio,
    receivables_vs_revenue
)
# ---------- 1. Page setup ----------
st.set_page_config(page_title="Aurum Ledger", layout="wide")

st.sidebar.page_link("app.py", label="The Dossier")
st.sidebar.page_link("pages/1_The_Jury.py", label="The Council")
st.sidebar.page_link("pages/2_Promise_Tracker.py", label="The Record")
st.sidebar.page_link("pages/3_Thesis_Killer.py", label="The Cross-Examination")

st.html("""
<style>
[data-testid="stMainBlockContainer"] { max-width: 1100px; padding: 4rem 3rem 3rem; }
h1 { letter-spacing: 0.02em; }
h2, h3 { padding-top: 0.5rem; }
hr { margin: 1.25rem 0; }
[data-baseweb="tab-list"] { gap: 2.5rem; }
</style>
""")

st.title("Aurum Ledger")
st.caption("Where every price must prove itself.")

# ---------- 2. Companies ----------
companies = {
    "Tata Consultancy Services": "TCS",
    "Infosys": "INFY",
    "HCL Technologies": "HCLTECH",
    "Wipro": "WIPRO",
    "Tech Mahindra": "TECHM",
    "LTIMindtree": "LTM",
    "Persistent Systems": "PERSISTENT",
    "Coforge": "COFORGE",
    "Mphasis": "MPHASIS",
    "Oracle Financial Services Software": "OFSS",
}

selected_company = st.sidebar.selectbox("Choose an IT company", list(companies.keys()))
symbol = companies[selected_company]

st.sidebar.divider()
st.sidebar.caption("Coverage: 10 Indian IT companies")
st.sidebar.caption("Data source: Yahoo Finance")


# ---------- 3. Get data ----------
@st.cache_data(ttl=3600, show_spinner=False)
def fetch_info(ticker):
    result = yf.Ticker(ticker + ".NS").info
    if not result.get("marketCap"):
        raise ValueError("details missing")
    return result


def get_info(ticker):
    try:
        return fetch_info(ticker)
    except Exception:
        return {}


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_reports(ticker):
    company = yf.Ticker(ticker + ".NS")
    prices = company.history(period="1y")
    if prices.empty:
        raise ValueError("Share-price data is unavailable.")
    return prices, company.income_stmt, company.balance_sheet, company.cashflow


stock = yf.Ticker(symbol + ".NS")

with st.spinner("Collecting company information..."):
    try:
        data, income_statement, balance_sheet, cash_flow = fetch_reports(symbol)
        info = get_info(symbol)
    except Exception as error:
        st.error("We couldn't retrieve the company data.")
        st.caption(f"Technical error: {error}")
        st.stop()

# ---------- 4. Company figures ----------
latest_price = data["Close"].iloc[-1]
latest_date = data.index[-1].strftime("%d %B %Y")

pe = roe = de = None  # always from the yearly report, like the other pages
market_cap = info.get("marketCap")
fcf = info.get("freeCashflow")

market_currency = info.get("currency") or "INR"
financial_currency = info.get("financialCurrency") or ("USD" if symbol == "INFY" else "INR")


def latest(table, row):
    try:
        return table.loc[row].dropna().iloc[0]
    except Exception:
        return None


def usd_to_inr():
    return yf.Ticker("INR=X").history(period="5d")["Close"].iloc[-1]


if market_cap is None:
    try:
        market_cap = stock.fast_info["marketCap"]
    except Exception:
        pass

profit = latest(income_statement, "Net Income")
equity = latest(balance_sheet, "Stockholders Equity")
debt = latest(balance_sheet, "Total Debt")

if pe is None and market_cap and profit is not None:
    try:
        rupee_profit = profit * usd_to_inr() if financial_currency == "USD" else profit
        if rupee_profit > 0:
            pe = market_cap / rupee_profit
            st.caption("P/E, ROE and debt use the last yearly report.")
    except Exception:
        pass

if roe is None and profit is not None and equity is not None and equity > 0:
    roe = profit / equity
if de is None and debt is not None and equity is not None and equity > 0:
    de = debt / equity * 100
if fcf is None:
    fcf = latest(cash_flow, "Free Cash Flow")
if fcf is not None and financial_currency == "USD":
    try:
        fcf *= usd_to_inr()
    except Exception:
        fcf = None


# ---------- 5. Formatting ----------
def format_money(value, currency="INR"):
    if value is None:
        return "Not available"
    if currency == "INR":
        return f"₹{value / 10000000:,.2f} crore"
    if currency == "USD":
        return f"${value / 1000000000:,.2f} billion"
    return f"{value:,.2f} {currency}"


def prepare_statement(statement, currency):
    table = statement.apply(pd.to_numeric, errors="coerce")
    money = ~table.index.astype(str).str.contains("EPS|Tax Rate|Shares|Share Issued")
    divisor, unit = {"INR": (1e7, "₹ crore"), "USD": (1e9, "US$ billion")}.get(currency, (1, currency))
    table.loc[money] = table.loc[money] / divisor
    table = table.round(2)
    table.columns = [
        column.strftime("%d %b %Y") if isinstance(column, pd.Timestamp) else str(column)
        for column in table.columns
    ]
    table.index.name = "Financial item"
    return table.reset_index(), f"{unit} (except per-share figures, share counts and rates)"


def display_statement(statement, currency, title, description):
    if statement is None or statement.empty:
        st.warning("This information is unavailable.")
        return

    st.subheader(title)
    st.caption(description)

    table, unit = prepare_statement(statement, currency)
    st.caption(f"Amounts in {unit}")
    st.dataframe(table, width="stretch", hide_index=True)

    key = title.lower().replace(" ", "_")

    # A toggle, not an expander: this is already inside an expander.
    if st.toggle("Understand every financial term", key=f"terms_{key}"):
        query = st.text_input("Search for a financial term", key=f"search_{key}")
        matches = [str(t) for t in statement.index if query.lower() in str(t).lower()]

        if not matches:
            st.info("No matching financial terms found.")

        for term in matches:
            st.markdown(f"### {term}")
            explanation = find_explanation(term)
            if explanation:
                st.markdown(f"**Simple meaning:** {explanation['simple']}")
                st.markdown(f"**Why it matters:** {explanation['why']}")
                st.markdown(f"**Technical definition:** {explanation['technical']}")
            else:
                st.info("Explanation pending for this term.")
            st.divider()


# ---------- 6. Header ----------
st.divider()
st.caption("THE DOSSIER  |  One company, examined in full.")
st.header(selected_company)
st.caption(f"NSE ticker: {symbol}.NS  |  Reporting currency: {financial_currency}")
st.caption(f"Latest available share-price data: {latest_date}")

# ---------- 7. Headline numbers and tabs ----------
a, b, c = st.columns(3)
a.metric("Share price", f"₹{latest_price:,.2f}")
b.metric("Market value", format_money(market_cap))
c.metric("P/E ratio", "Not available" if pe is None else f"{pe:.2f}")

with st.expander("Words explained"):
    st.markdown("""
**Share**: one tiny slice of a company.

**Share price**: what one slice costs.

**Market value**: what all the slices cost together.

**P/E**: how many rupees you pay to own 1 rupee of yearly profit.

**ROE**: how many rupees the owners' 100 rupees earns in a year.

**Debt to equity**: borrowed money compared with the owners' own money.

**Free cash flow**: spare money left after paying for what the company needs.

**Reverse DCF**: asking how fast the company must grow to be worth today's price.

**Crore**: one hundred lakh.
""")

verdict_box = st.container(border=True)

overview_tab, health_tab, valuation_tab, statements_tab = st.tabs(
    ["Overview", "Financial Health", "Valuation", "Financial Statements"]
)

# ---------- 8. Overview ----------
with overview_tab:
    st.subheader("Share price over the last year")
    st.line_chart(data["Close"])

    with st.expander("Understand the share-price chart"):
        st.write("**What is a share price?**")
        st.write(
            "Imagine a company is divided into many tiny ownership pieces. "
            "Each piece is called a share. Its price tells us how much "
            "people are currently paying for one piece."
        )
        st.write("**What does the chart show?**")
        st.write(
            "The line shows how the share price changed over time. "
            "A rising line means the share became more expensive. "
            "A falling line means it became cheaper."
        )
        st.warning(
            "A rising share price does not automatically mean "
            "the company is financially strong."
        )

# ---------- 9. Financial health ----------
with health_tab:
    st.subheader("How healthy is the business?")
    st.write(
        "These measurements help us understand how the company "
        "makes profits, uses money and manages borrowing."
    )

    cards = [
        (
            "PRICE TO EARNINGS", "P/E ratio",
            "Not available" if pe is None else f"{pe:.2f}",
            "How much investors pay for every ₹1 of the company's earnings per share.",
            [
                "**Imagine:** A lemonade stall earns ₹1 in profit for each ownership piece. "
                "If someone pays ₹25 for that piece, its P/E is 25.",
                "**Technical formula:** Share price ÷ Earnings per share.",
                "A high P/E can mean investors expect strong future growth. "
                "It can also mean the share is expensive.",
            ],
        ),
        (
            "RETURN ON EQUITY", "ROE",
            "Not available" if roe is None else f"{roe * 100:.2f}%",
            "How much profit a company generates from shareholders' money.",
            [
                "**Imagine:** You give a lemonade stall ₹100. It earns ₹20 in profit. "
                "That is a 20% return on your money.",
                "**Technical formula:** Net income ÷ Shareholders' equity.",
                "ROE helps us understand how effectively a company uses its shareholders' funds.",
            ],
        ),
        (
            "DEBT TO EQUITY", "Debt-to-equity",
            "Not available" if de is None else f"{de / 100:.2f}",
            "How much the company borrows compared with the money belonging to shareholders.",
            [
                "**Imagine:** A stall has ₹100 of its own money and borrows ₹50. "
                "Its debt-to-equity is 0.50.",
                "**Technical formula:** Total debt ÷ Shareholders' equity.",
                "More borrowing can increase financial risk, "
                "but the appropriate level depends on the business.",
            ],
        ),
    ]

    for column, (heading, label, value, meaning, details) in zip(st.columns(3), cards):
        with column.container(border=True):
            st.caption(heading)
            st.metric(label, value)
            st.write(meaning)
            with st.expander("What does this mean?"):
                for line in details:
                    st.write(line)

    st.subheader("Things worth investigating")
    flags = 0

    if pe is not None and pe > 40:
        st.warning(
            "P/E is above 40. Investors are paying a relatively "
            "high price compared with current earnings."
        )
        flags += 1
    if roe is not None and roe < 0.15:
        st.warning(
            "ROE is below 15%. The company may be generating "
            "relatively low returns on shareholders' funds."
        )
        flags += 1
    if de is not None and de > 100:
        st.warning(
            "Debt-to-equity is above 1. The reported ratio "
            "indicates more debt than shareholders' equity."
        )
        flags += 1

    if pe is None or roe is None or de is None:
        st.info("Some information is missing. We could not complete every warning check.")
    elif flags == 0:
        st.success("None of these three warning conditions were triggered.")

    with st.expander("How do these warning checks work?"):
        st.write("- P/E above 40 triggers a warning.")
        st.write("- ROE below 15% triggers a warning.")
        st.write("- Debt-to-equity above 1.00 triggers a warning.")
        st.caption(
            "These are preliminary screening thresholds, not universal rules. "
            "A warning does not automatically mean a company is bad."
        )


# ---------- 10. Reverse DCF ----------
with valuation_tab:
    st.markdown("**Change the assumptions**")
    required = st.slider("Yearly return you want (%)", 10, 16, 12) / 100
    terminal = st.slider("Growth after year 10 (%)", 3, 7, 5) / 100


def dcf_value(cash, growth):
    """Today's value of 10 years of cash plus everything after."""
    value = 0
    for year in range(1, 11):
        cash *= 1 + growth
        value += cash / (1 + required) ** year
    return value + cash * (1 + terminal) / (required - terminal) / (1 + required) ** 10


expected = None

with valuation_tab:
    st.subheader("What does today's price expect?")
    st.write(
        "Reverse DCF works backwards from the company's current market value "
        "to estimate the future cash-flow growth that the current price implies."
    )
    st.caption(
        "DCF means Discounted Cash Flow. It estimates what "
        "future company cash is worth in today's money."
    )

    if not market_cap or fcf is None or not fcf > 0:
        st.warning(
            "We cannot calculate Reverse DCF because "
            "market value or positive free cash flow is unavailable."
        )
    elif dcf_value(fcf, -0.30) > market_cap:
        st.warning("The implied growth is below -30% a year, outside this model's range.")
    elif dcf_value(fcf, 0.50) < market_cap:
        st.warning("The implied growth is above 50% a year, outside this model's range.")
    else:
        low, high = -0.30, 0.50
        for _ in range(100):
            middle = (low + high) / 2
            if dcf_value(fcf, middle) > market_cap:
                high = middle
            else:
                low = middle
        expected = (low + high) / 2

        st.metric("Annual cash-flow growth implied by this model", f"{expected * 100:.2f}%")
        st.caption(
            "The estimated yearly growth rate needed for the "
            "modelled cash flows to match today's market value."
        )

        col1, col2 = st.columns(2)
        with col1:
            st.metric("Market capitalisation", format_money(market_cap, market_currency))
            st.caption("The total market value of all the company's outstanding shares.")
        with col2:
            st.metric("Free cash flow", format_money(fcf, market_currency))
            st.caption("Cash remaining after operating expenses and capital spending.")

        with st.expander("Understand the Reverse DCF model"):
            st.write("**Why do we use Reverse DCF?**")
            st.write(
                "Instead of guessing what a company is worth, we start with its current "
                "market value and ask: what future cash-flow growth would justify this price?"
            )
            st.write("**Assumptions in our current model:**")
            st.write("- Forecast period: 10 years.")
            st.write(f"- Required return: {required:.0%} per year.")
            st.write(f"- Long-term growth: {terminal:.0%} per year.")
            st.write("- Starting figure: current free cash flow.")
            st.write("- Growth is assumed to be constant every year.")
            st.warning(
                "This is a simplified model, not a guaranteed forecast. Its output depends "
                "heavily on the assumptions and the reliability of the starting cash-flow figure."
            )

# ---------- 11. Financial statements ----------
with statements_tab:
    st.subheader("Understand the company's financial records")
    st.write(
        "A company has three important financial statements. Together, they help us "
        "understand where its money comes from, where it goes and what the company owns."
    )

    with st.expander("1. Annual Income Statement"):
        st.write("**In simple English:** How much money did the company earn, spend and keep as profit?")
        st.caption("Technical meaning: A report of income and expenses over a financial reporting period.")
        display_statement(income_statement, financial_currency, "Income Statement",
                          "Revenue, expenses, operating profit and net profit.")

    with st.expander("2. Annual Balance Sheet"):
        st.write("**In simple English:** What does the company own, what does it owe, and what belongs to its shareholders?")
        st.caption("Technical meaning: A report of assets, liabilities and shareholders' equity at a particular date.")
        display_statement(balance_sheet, financial_currency, "Balance Sheet",
                          "Assets, liabilities and shareholders' equity.")

    with st.expander("3. Annual Cash Flow Statement"):
        st.write("**In simple English:** How much actual cash came in, and how much cash went out?")
        st.caption("Technical meaning: A report of cash movements from operating, investing and financing activities.")
        display_statement(cash_flow, financial_currency, "Cash Flow Statement",
                          "Operating, investing and financing cash flows.")


# ---------- 12. Expectation vs reality ----------
def past_growth(table, row):
    """Yearly growth between the oldest and newest annual report."""
    try:
        values = table.loc[row].dropna().sort_index()
        first, last = values.iloc[0], values.iloc[-1]
        years = (values.index[-1] - values.index[0]).days / 365.25
        if years < 1.5 or first <= 0 or last <= 0:
            return None
        rate = (last / first) ** (1 / years) - 1
        return rate, f"{values.index[0]:%b %Y} to {values.index[-1]:%b %Y}"
    except Exception:
        return None


with valuation_tab:
    st.subheader("Expectation vs reality")
    st.write("What the price expects, next to what the company actually did.")
    rows = []

    if expected is not None:
        rows.append({
            "What": "Price expects: spare cash growth, next 10 years",
            "Per year": f"{expected * 100:.1f}%",
            "Source": "Our reverse DCF (Yahoo Finance data)",
        })

    for label, table, row, report in [
        ("Actual: spare cash growth", cash_flow, "Free Cash Flow", "cash flow statement"),
        ("Actual: sales growth", income_statement, "Total Revenue", "income statement"),
        ("Actual: profit growth", income_statement, "Net Income", "income statement"),
    ]:
        result = past_growth(table, row)
        rows.append({
            "What": label if result is None else f"{label}, {result[1]}",
            "Per year": "Not available" if result is None else f"{result[0] * 100:.1f}%",
            "Source": f"Yahoo Finance annual {report}, row '{row}'",
        })

    st.dataframe(rows, hide_index=True, width="stretch")
    st.caption(
        f"Actual growth is measured in {financial_currency}. The past covers only a few years, "
        "while the price looks 10 years ahead. Past growth does not promise future growth."
    )

# ---------- 13. Cash truth test ----------
with health_tab:
    st.subheader("Cash truth test")
    st.write("Profit is what the books say was earned. Operating cash flow is the money that actually came in from daily work.")

    try:
        pairs = pd.DataFrame({
            "profit": income_statement.loc["Net Income"],
            "cash": cash_flow.loc["Operating Cash Flow"],
        }).dropna().sort_index()
    except Exception:
        pairs = pd.DataFrame()

    if len(pairs) < 2:
        st.info("Not enough data to run this test.")
    else:
        st.dataframe(
            [{
                "Year ending": f"{date:%b %Y}",
                "Profit": format_money(row["profit"], financial_currency),
                "Operating cash flow": format_money(row["cash"], financial_currency),
                "Cash per 1 of profit": f"{row['cash'] / row['profit']:.2f}" if row["profit"] > 0 else "Loss year",
            } for date, row in pairs.iterrows()],
            hide_index=True,
            width="stretch",
        )

        old, new = pairs.iloc[-2], pairs.iloc[-1]
        total_profit = pairs["profit"].sum()
        flagged = False

        if new["profit"] > old["profit"] and new["cash"] < old["cash"]:
            st.warning("Flag: in the latest year, profit went up but cash from daily work went down.")
            flagged = True
        if total_profit > 0 and pairs["cash"].sum() / total_profit < 0.8:
            st.warning("Flag: across these years, less than 0.80 of cash came in for every 1 of profit.")
            flagged = True
        if not flagged:
            st.success("Neither cash warning was triggered.")

        st.caption(
            "Source: Yahoo Finance annual income statement (row 'Net Income') and cash flow statement "
            "(row 'Operating Cash Flow'). The 0.80 limit is our own screening rule. "
            "A flag means look closer, not that something is wrong."
        )

# ---------- 14. Valuation range ----------
with valuation_tab:
    st.subheader("Valuation range")
    st.write("Nobody knows the one true price. So here are three, based on slower, similar and faster growth.")

    history = past_growth(cash_flow, "Free Cash Flow")

    if history is None or fcf is None or not fcf > 0 or not market_cap:
        st.info("Not enough real data to build a range for this company.")
    else:
        base = min(max(history[0], 0.0), 0.15)
        scenarios = [("Slower growth", base - 0.03), ("Similar to the past", base), ("Faster growth", base + 0.03)]

        for card, (name, g) in zip(st.columns(3), scenarios):
            with card.container(border=True):
                st.metric(name, f"₹{latest_price * dcf_value(fcf, g) / market_cap:,.0f}")
                st.caption(f"Spare cash grows {g * 100:.1f}% a year for 10 years.")

        st.markdown(f"**Today's share price: ₹{latest_price:,.0f}**")
        st.caption(
            f"Source: Yahoo Finance. Past spare cash growth was {history[0] * 100:.1f}% a year ({history[1]}); "
            f"we keep the starting figure between 0% and 15%. Our assumptions: {required:.0%} required return and "
            f"{terminal:.0%} growth after year 10. Changing them changes the values a lot. This is not a price target or advice."
        )

# ---------- Verdict ----------
with verdict_box:
    st.subheader("The verdict so far")
    actual = past_growth(cash_flow, "Free Cash Flow")
    left, right = st.columns(2)
    left.metric("Spare cash growth the price expects",
                "Not available" if expected is None else f"{expected * 100:.1f}% a year")
    right.metric("Spare cash growth actually delivered",
                 "Not available" if actual is None else f"{actual[0] * 100:.1f}% a year")
    if expected is not None and actual is not None:
        if expected > actual[0]:
            st.warning("The price expects faster growth than the recent past.")
        else:
            st.success("The price expects no more than the recent past delivered.")
    warnings = [text for hit, text in [
        (pe is not None and pe > 40, "P/E above 40"),
        (roe is not None and roe < 0.15, "ROE below 15%"),
        (de is not None and de > 100, "debt above owners' money"),
    ] if hit]
    st.write("Warnings: " + (", ".join(warnings) if warnings else "none from the checks we could run."))
    st.caption("A screen based on past reports and your assumptions, not advice.")

# ---------- 15. Footer ----------
st.divider()
st.caption(
    "Aurum Ledger is an educational financial research project. Data is retrieved from "
    "Yahoo Finance and may be delayed, incomplete or inaccurate. All calculations and "
    "source figures should be independently checked."
)
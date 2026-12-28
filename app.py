
import pandas as pd
import streamlit as st
import yfinance as yf
from knowledge.financial_dictionary import find_explanation


# ==========================================================
# 1. PAGE CONFIGURATION
# ==========================================================

st.set_page_config(
    page_title="Aurum Ledger",
    layout="wide"
)

st.sidebar.page_link("app.py", label="The Dossier")
st.sidebar.page_link("pages/1_The_Jury.py", label="The Council")
st.sidebar.page_link("pages/2_Promise_Tracker.py", label="The Record")
st.sidebar.page_link("pages/3_Thesis_Killer.py", label="The Cross-Examination")

st.html("""
<style>
[data-testid="stMainBlockContainer"] {
    max-width: 1100px;
    padding: 4rem 3rem 3rem;
}
h1 { letter-spacing: 0.02em; }
h2, h3 { padding-top: 0.5rem; }
hr { margin: 1.25rem 0; }
[data-baseweb="tab-list"] { gap: 2.5rem; }
</style>
""")

st.title("Aurum Ledger")
st.caption("Where every price must prove itself.")



# ==========================================================
# 2. COMPANY DATABASE
# ==========================================================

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
    "Oracle Financial Services Software": "OFSS"
}

selected_company = st.sidebar.selectbox(
    "Choose an IT company",
    list(companies.keys())
)

symbol = companies[selected_company]

st.sidebar.divider()
st.sidebar.caption("Coverage: 10 Indian IT companies")
st.sidebar.caption("Data source: Yahoo Finance")


# ==========================================================
# 3. RETRIEVE COMPANY DATA
# ==========================================================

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


stock = yf.Ticker(symbol + ".NS")

with st.spinner("Collecting company information..."):

    try:
        data = stock.history(period="1y")
        info = get_info(symbol)

        income_statement = stock.income_stmt
        balance_sheet = stock.balance_sheet
        cash_flow = stock.cashflow

    except Exception as error:
        st.error("We couldn't retrieve the company data.")
        st.caption(f"Technical error: {error}")
        st.stop()


if data.empty:
    st.error("Historical share-price data is unavailable.")
    st.stop()


# ==========================================================
# 4. COMPANY INFORMATION
# ==========================================================

financial_currency = info.get("financialCurrency")
market_currency = info.get("currency") or financial_currency

latest_price = data["Close"].iloc[-1]
latest_date = data.index[-1].strftime("%d %B %Y")

pe = info.get("trailingPE")
roe = info.get("returnOnEquity")
de = info.get("debtToEquity")

market_cap = info.get("marketCap")
fcf = info.get("freeCashflow")

# Backup when Yahoo does not send company details
market_currency = market_currency or "INR"
financial_currency = financial_currency or {"TCS": "INR", "INFY": "USD"}.get(symbol)

if market_cap is None:
    try:
        market_cap = stock.fast_info["marketCap"]
    except Exception:
        pass

if pe is None and market_cap and financial_currency:
    try:
        profit = income_statement.loc["Net Income"].dropna().iloc[0]
        if financial_currency == "USD":
            profit *= yf.Ticker("INR=X").history(period="5d")["Close"].iloc[-1]
        if profit > 0:
            pe = market_cap / profit
            st.caption("P/E is estimated from the last yearly report.")
    except Exception:
        pass



# ==========================================================
# 5. NUMBER FORMATTING FUNCTIONS
# ==========================================================

# Fill remaining gaps from the yearly reports
financial_currency = financial_currency or ("USD" if symbol == "INFY" else "INR")


def latest(table, row):
    try:
        return table.loc[row].dropna().iloc[0]
    except Exception:
        return None


profit = latest(income_statement, "Net Income")
equity = latest(balance_sheet, "Stockholders Equity")
debt = latest(balance_sheet, "Total Debt")

if roe is None and profit is not None and equity is not None and equity > 0:
    roe = profit / equity
if de is None and debt is not None and equity is not None and equity > 0:
    de = debt / equity * 100
if fcf is None:
    fcf = latest(cash_flow, "Free Cash Flow")

if fcf is not None and financial_currency == "USD":
    try:
        fcf *= yf.Ticker("INR=X").history(period="5d")["Close"].iloc[-1]
    except Exception:
        fcf = None


def format_money(value, currency="INR"):

    if value is None:
        return "Not available"

    if currency == "INR":
        return f"₹{value / 10000000:,.2f} crore"

    if currency == "USD":
        return f"${value / 1000000000:,.2f} billion"

    return f"{value:,.2f} {currency or 'currency unavailable'}"


def prepare_statement(statement, currency):

    if statement is None or statement.empty:
        return None, None

    formatted = statement.copy()

    # Convert INR figures into crore for display.
    # Original source data remains unchanged.

    if currency == "INR":
        unit_label = "₹ crore"

        for column in formatted.columns:
            if pd.api.types.is_numeric_dtype(formatted[column]):
                formatted[column] = formatted[column] / 10000000

    else:
        unit_label = currency or "Source currency"

    formatted = formatted.round(2)

    # Make financial item names visible as a normal column.

    formatted.index.name = "Financial item"

    formatted = formatted.reset_index()

    # Make reporting period names easier to understand.

    formatted.columns = [
        column.strftime("%d %b %Y")
        if isinstance(column, (pd.Timestamp,))
        else str(column)
        for column in formatted.columns
    ]

    formatted = formatted.rename(
        columns={formatted.columns[0]: "Financial item"}
    )

    return formatted, unit_label



def display_statement(statement, currency, title, description):
    words = {
        "Total Revenue": "All the money that came in from selling.",
        "Operating Income": "Money left from the main work after paying its costs.",
        "Net Income": "Money left after paying everything. This is the profit.",
        "Total Assets": "Everything the company has.",
        "Total Liabilities Net Minority Interest": "Everything the company has to pay others.",
        "Stockholders Equity": "What is left for owners after paying everyone.",
        "Cash And Cash Equivalents": "Money ready to use right now.",
        "Total Debt": "Money the company borrowed and must give back.",
        "Operating Cash Flow": "Real money the daily work brought in.",
        "Capital Expenditure": "Money spent on big things like buildings and computers. Minus means money went out.",
        "Free Cash Flow": "Spare money left after buying the big things.",
        "Cash Dividends Paid": "Money shared with owners. Minus means money went out.",
    }
    if statement is None or statement.empty:
        st.warning("This information is unavailable.")
        return
    rows = [row for row in words if row in statement.index]
    table, unit = prepare_statement(statement.loc[rows], currency)
    st.caption(f"Amounts in {unit}")
    st.dataframe(table, width="stretch", hide_index=True)
    for row in rows:
        st.markdown(f"**{row}**: {words[row]}")


# ==========================================================
# 6. COMPANY HEADER
# ==========================================================

st.divider()

st.caption("THE DOSSIER  |  One company, examined in full.")
st.header(selected_company)

st.caption(
    f"NSE ticker: {symbol}.NS"
    f"  |  Reporting currency: {financial_currency or 'Not available'}"
)

st.caption(f"Latest available share-price data: {latest_date}")


# ==========================================================
# 7. MAIN NAVIGATION
# ==========================================================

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

overview_tab, health_tab, valuation_tab, statements_tab = st.tabs(
    [
        "Overview",
        "Financial Health",
        "Valuation",
        "Financial Statements"
    ]
)


# ==========================================================
# 8. OVERVIEW
# ==========================================================

with overview_tab:

    st.subheader("Company at a glance")



    st.subheader("Share price over the last year")

    st.line_chart(data["Close"])

    with st.expander("Understand the share-price chart"):

        st.write(
            "**What is a share price?**"
        )

        st.write(
            "Imagine a company is divided into many tiny ownership pieces. "
            "Each piece is called a share. Its price tells us how much "
            "people are currently paying for one piece."
        )

        st.write(
            "**What does the chart show?**"
        )

        st.write(
            "The line shows how the share price changed over time. "
            "A rising line means the share became more expensive. "
            "A falling line means it became cheaper."
        )

        st.warning(
            "A rising share price does not automatically mean "
            "the company is financially strong."
        )


# ==========================================================
# 9. FINANCIAL HEALTH
# ==========================================================

with health_tab:

    st.subheader("How healthy is the business?")

    st.write(
        "These measurements help us understand how the company "
        "makes profits, uses money and manages borrowing."
    )

    col1, col2, col3 = st.columns(3)

    with col1:

        with st.container(border=True):

            st.caption("PRICE TO EARNINGS")

            st.metric(
                "P/E ratio",
                "Not available" if pe is None else f"{pe:.2f}"
            )

            st.write(
                "How much investors pay for every ₹1 "
                "of the company's earnings per share."
            )

            with st.expander("What does this mean?"):

                st.write(
                    "**Imagine:** A lemonade stall earns ₹1 in profit "
                    "for each ownership piece. If someone pays ₹25 "
                    "for that piece, its P/E is 25."
                )

                st.write(
                    "**Technical formula:** "
                    "Share price ÷ Earnings per share."
                )

                st.write(
                    "A high P/E can mean investors expect strong future "
                    "growth. It can also mean the share is expensive."
                )

    with col2:

        with st.container(border=True):

            st.caption("RETURN ON EQUITY")

            st.metric(
                "ROE",
                "Not available" if roe is None else f"{roe * 100:.2f}%"
            )

            st.write(
                "How much profit a company generates "
                "from shareholders' money."
            )

            with st.expander("What does this mean?"):

                st.write(
                    "**Imagine:** You give a lemonade stall ₹100. "
                    "It earns ₹20 in profit. That is a 20% return "
                    "on your money."
                )

                st.write(
                    "**Technical formula:** "
                    "Net income ÷ Average shareholders' equity."
                )

                st.write(
                    "ROE helps us understand how effectively "
                    "a company uses its shareholders' funds."
                )

    with col3:

        with st.container(border=True):

            st.caption("DEBT TO EQUITY")

            st.metric(
                "Debt-to-equity",
                "Not available" if de is None else f"{de / 100:.2f}"
            )

            st.write(
                "How much the company borrows compared "
                "with the money belonging to shareholders."
            )

            with st.expander("What does this mean?"):

                st.write(
                    "**Imagine:** A stall has ₹100 of its own money "
                    "and borrows ₹50. Its debt-to-equity is 0.50."
                )

                st.write(
                    "**Technical formula:** "
                    "Total debt ÷ Shareholders' equity."
                )

                st.write(
                    "More borrowing can increase financial risk, "
                    "but the appropriate level depends on the business."
                )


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

        st.info(
            "Some information is missing. "
            "We could not complete every warning check."
        )

    elif flags == 0:

        st.success(
            "None of these three warning conditions were triggered."
        )

    with st.expander("How do these warning checks work?"):

        st.write("- P/E above 40 triggers a warning.")
        st.write("- ROE below 15% triggers a warning.")
        st.write("- Debt-to-equity above 1.00 triggers a warning.")

        st.caption(
            "These are preliminary screening thresholds, "
            "not universal rules. A warning does not automatically "
            "mean a company is bad."
        )


# ==========================================================
# 10. VALUATION — REVERSE DCF
# ==========================================================

with valuation_tab:

    st.subheader("What does today's price expect?")

    st.write(
        "Reverse DCF works backwards from the company's current "
        "market value to estimate the future cash-flow growth "
        "that the current price implies."
    )

    st.caption(
        "DCF means Discounted Cash Flow. It estimates what "
        "future company cash is worth in today's money."
    )

    if market_cap is None or fcf is None or fcf <= 0:

        st.warning(
            "We cannot calculate Reverse DCF because "
            "market value or positive free cash flow is unavailable."
        )

    elif not financial_currency:

        st.warning(
            "The currency of the financial cash-flow figure "
            "does not match the market-value currency. "
            "We are withholding the calculation rather than "
            "showing a potentially misleading result."
        )

    else:

        required_return = 0.12
        terminal_growth = 0.05
        forecast_years = 10

        low = -0.30
        high = 0.50

        for i in range(100):

            growth = (low + high) / 2

            cash = fcf
            value = 0

            for year in range(1, forecast_years + 1):

                cash = cash * (1 + growth)

                value += cash / (
                    (1 + required_return) ** year
                )

            terminal_value = (
                cash * (1 + terminal_growth)
                / (required_return - terminal_growth)
            )

            value += terminal_value / (
                (1 + required_return) ** forecast_years
            )

            if value > market_cap:
                high = growth
            else:
                low = growth

        st.metric(
            "Annual cash-flow growth implied by this model",
            f"{growth * 100:.2f}%"
        )

        st.caption(
            "The estimated yearly growth rate needed for the "
            "modelled cash flows to match today's market value."
        )


        col1, col2 = st.columns(2)

        with col1:

            st.metric(
                "Market capitalisation",
                format_money(market_cap, market_currency)
            )

            st.caption(
                "The total market value of all the company's "
                "outstanding shares."
            )

        with col2:

            st.metric(
                "Free cash flow",
                format_money(fcf, market_currency)
            )

            st.caption(
                "Cash remaining after operating expenses "
                "and capital spending."
            )

        with st.expander("Understand the Reverse DCF model"):

            st.write(
                "**Why do we use Reverse DCF?**"
            )

            st.write(
                "Instead of guessing what a company is worth, "
                "we start with its current market value and ask: "
                "what future cash-flow growth would justify this price?"
            )

            st.write("**Assumptions in our current model:**")

            st.write("- Forecast period: 10 years.")
            st.write("- Required return: 12% per year.")
            st.write("- Long-term growth: 5% per year.")
            st.write("- Starting figure: current free cash flow.")
            st.write("- Growth is assumed to be constant every year.")

            st.warning(
                "This is a simplified model, not a guaranteed forecast. "
                "Its output depends heavily on the assumptions and "
                "the reliability of the starting cash-flow figure."
            )


# ==========================================================
# 11. FINANCIAL STATEMENTS
# ==========================================================

with statements_tab:

    st.subheader("Understand the company's financial records")

    st.write(
        "A company has three important financial statements. "
        "Together, they help us understand where its money comes from, "
        "where it goes and what the company owns."
    )


    with st.expander("1. Annual Income Statement"):

        st.write(
            "**In simple English:** How much money did the company "
            "earn, spend and keep as profit?"
        )

        st.caption(
            "Technical meaning: A report of income and expenses "
            "over a financial reporting period."
        )

        display_statement(
            income_statement,
            financial_currency,
            "Income Statement",
            "Revenue, expenses, operating profit and net profit."
        )

    with st.expander("2. Annual Balance Sheet"):

        st.write(
            "**In simple English:** What does the company own, "
            "what does it owe, and what belongs to its shareholders?"
        )

        st.caption(
            "Technical meaning: A report of assets, liabilities "
            "and shareholders' equity at a particular date."
        )

        display_statement(
            balance_sheet,
            financial_currency,
            "Balance Sheet",
            "Assets, liabilities and shareholders' equity."
        )

    with st.expander("3. Annual Cash Flow Statement"):

        st.write(
            "**In simple English:** How much actual cash came in, "
            "and how much cash went out?"
        )

        st.caption(
            "Technical meaning: A report of cash movements from "
            "operating, investing and financing activities."
        )

        display_statement(
            cash_flow,
            financial_currency,
            "Cash Flow Statement",
            "Operating, investing and financing cash flows."
        )


# ==========================================================
# 12. FOOTER
# ==========================================================

st.divider()

st.caption(
    "Aurum Ledger is an educational financial research project. "
    "Data is retrieved from Yahoo Finance and may be delayed, "
    "incomplete or inaccurate. All calculations and source figures "
    "should be independently checked."
)


# ==========================================================
# 13. EXPECTATION VS REALITY
# ==========================================================

def past_growth(table, row):
    """Yearly growth between the oldest and newest annual report."""
    try:
        values = table.loc[row].dropna().sort_index()
        first, last = values.iloc[0], values.iloc[-1]
        years = (values.index[-1] - values.index[0]).days / 365.25
        if years < 1.5 or first <= 0 or last <= 0:
            return None
        rate = (last / first) ** (1 / years) - 1
        period = f"{values.index[0]:%b %Y} to {values.index[-1]:%b %Y}"
        return rate, period
    except Exception:
        return None


with valuation_tab:

    st.subheader("Expectation vs reality")
    st.write("What the price expects, next to what the company actually did.")

    expected = globals().get("growth")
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


# ==========================================================
# 14. CASH TRUTH TEST
# ==========================================================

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


# ==========================================================
# 15. VALUATION RANGE
# ==========================================================

with valuation_tab:

    st.subheader("Valuation range")
    st.write("Nobody knows the one true price. So here are three, based on slower, similar and faster growth.")

    history = past_growth(cash_flow, "Free Cash Flow")

    if history is None or fcf is None or fcf <= 0 or not market_cap:
        st.info("Not enough real data to build a range for this company.")
    else:
        base = min(max(history[0], 0.0), 0.15)
        cards = st.columns(3)

        for card, name, g in zip(
            cards,
            ["Slower growth", "Similar to the past", "Faster growth"],
            [max(base - 0.03, 0.0), base, base + 0.03],
        ):
            cash, value = fcf, 0
            for year in range(1, 11):
                cash *= 1 + g
                value += cash / 1.12 ** year
            value += cash * 1.05 / (0.12 - 0.05) / 1.12 ** 10

            with card.container(border=True):
                st.metric(name, f"₹{latest_price * value / market_cap:,.0f}")
                st.caption(f"Spare cash grows {g * 100:.1f}% a year for 10 years.")

        st.markdown(f"**Today's share price: ₹{latest_price:,.0f}**")
        st.caption(
            f"Source: Yahoo Finance. Past spare cash growth was {history[0] * 100:.1f}% a year ({history[1]}); "
            "we keep the starting figure between 0% and 15%. Our assumptions: 12% required return and "
            "5% growth after year 10. Changing them changes the values a lot. This is not a price target or advice."
        )

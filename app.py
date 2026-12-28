
import pandas as pd
import streamlit as st
import yfinance as yf
from knowledge.financial_dictionary import find_explanation


# ==========================================================
# 1. PAGE CONFIGURATION
# ==========================================================

st.set_page_config(
    page_title="Stock Court",
    page_icon="⚖️",
    layout="wide"
)

st.title("⚖️ Stock Court")
st.caption("Evidence before opinions.")

st.write(
    "Understand businesses through their financial numbers. "
    "Every technical concept is explained in simple English."
)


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

stock = yf.Ticker(symbol + ".NS")

with st.spinner("Collecting company information..."):

    try:
        data = stock.history(period="1y")
        info = stock.info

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


# ==========================================================
# 5. NUMBER FORMATTING FUNCTIONS
# ==========================================================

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

    formatted, unit_label = prepare_statement(
        statement,
        currency
    )

    st.subheader(title)
    st.caption(description)

    if formatted is None:
        st.warning("This financial statement is unavailable.")
        return

    st.caption(f"Displayed units: {unit_label}")

    # Display the original financial figures.

    st.dataframe(
        formatted,
        width="stretch",
        height=450,
        hide_index=True,
        column_config={
            "Financial item": st.column_config.TextColumn(
                "Financial item",
                width="large"
            )
        }
    )

    # ======================================================
    # FINANCIAL DICTIONARY
    # ======================================================

    with st.expander("Understand every financial term"):

        st.write(
            "Explore the meaning, importance and technical "
            "definition of the financial items in this statement."
        )

        search = st.text_input(
            "Search for a financial term",
            key=f"dictionary_search_{title}",
            placeholder="Example: Goodwill, Revenue, Treasury Stock..."
        )

        explained_terms = []
        unexplained_terms = []

        # Match actual statement rows with our dictionary.

        for item in statement.index:

            term = str(item)

            explanation = find_explanation(term)

            if explanation is not None:
                explained_terms.append((term, explanation))
            else:
                unexplained_terms.append(term)

        # Filter terms using the search box.

        search_text = search.strip().lower()

        matching_terms = [
            (term, explanation)
            for term, explanation in explained_terms
            if (
                not search_text
                or search_text in term.lower()
                or search_text in explanation["simple"].lower()
                or search_text in explanation["why"].lower()
                or search_text in explanation["technical"].lower()
            )
        ]

        # Display recognised financial terms.

        if matching_terms:

            for term, explanation in matching_terms:

                with st.container(border=True):

                    st.markdown(f"### {term}")

                    st.markdown("**Simple meaning**")

                    st.write(explanation["simple"])

                    st.markdown("**Why it matters**")

                    st.write(explanation["why"])

                    st.markdown("**Technical definition**")

                    st.write(explanation["technical"])

        else:

            st.info(
                "No explained financial terms match your search."
            )

        # Display terms that still need explanations.

        matching_unknown = [
            term
            for term in unexplained_terms
            if not search_text or search_text in term.lower()
        ]

        if matching_unknown:

            st.divider()

            st.warning(
                f"{len(matching_unknown)} source term(s) "
                "still need explanations."
            )

            st.write(
                "We have deliberately not invented definitions "
                "for these accounting labels:"
            )

            for term in matching_unknown:
                st.write(f"- {term}")



# ==========================================================
# 6. COMPANY HEADER
# ==========================================================

st.divider()

st.header(selected_company)

st.caption(
    f"NSE ticker: {symbol}.NS"
    f"  |  Reporting currency: {financial_currency or 'Not available'}"
)

st.success(
    f"Latest available share-price data: {latest_date}"
)


# ==========================================================
# 7. MAIN NAVIGATION
# ==========================================================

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

    st.metric(
        "Latest closing share price",
        f"₹{latest_price:,.2f}"
    )

    st.caption(
        "The latest available closing price of one share. "
        "A share represents a small ownership piece of a company."
    )

    st.divider()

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

    st.divider()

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

    elif not financial_currency or market_currency != financial_currency:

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

        st.divider()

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
                format_money(fcf, financial_currency)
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

    st.divider()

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

    st.divider()

    with st.expander("Raw source data — technical inspection"):

        st.write(
            "These are the original source figures before display formatting."
        )

        st.caption(
            "Use these to inspect the figures supplied by Yahoo Finance."
        )

        raw_choice = st.selectbox(
            "Choose a statement",
            [
                "Income Statement",
                "Balance Sheet",
                "Cash Flow Statement"
            ],
            key="raw_statement_choice"
        )

        raw_statements = {
            "Income Statement": income_statement,
            "Balance Sheet": balance_sheet,
            "Cash Flow Statement": cash_flow
        }

        raw_statement = raw_statements[raw_choice]

        if raw_statement is None or raw_statement.empty:

            st.warning("No raw statement data is available.")

        else:

            st.dataframe(
                raw_statement,
                width="stretch",
                height=450
            )


# ==========================================================
# 12. FOOTER
# ==========================================================

st.divider()

st.caption(
    "Stock Court is an educational financial research project. "
    "Data is retrieved from Yahoo Finance and may be delayed, "
    "incomplete or inaccurate. All calculations and source figures "
    "should be independently checked."
)

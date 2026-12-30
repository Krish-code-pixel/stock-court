
import re
import pandas as pd
import streamlit as st
from knowledge.layout import brief
from knowledge.companies import names, pick
import yfinance as yf

from knowledge.financial_dictionary import find_explanation
from knowledge.earnings_quality import earnings_quality_report


# ---------- 1. Page setup ----------

st.set_page_config(page_title="Aurum Ledger", layout="wide")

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

brief('What is this company, and what does its price ask you to believe?',
      'A good company can still be a poor purchase at too high a price.',
      'Read anything marked for a closer look, then test your reason in The Cross-Examination.')


# ---------- 2. Companies ----------

with st.sidebar:
    symbol = pick("Search any NSE company")
selected_company = names()[symbol]

st.sidebar.divider()
st.sidebar.caption("Company list: NSE main board")
st.sidebar.caption("Data source: Yahoo Finance")


# ---------- 3. Get data ----------

@st.cache_data(ttl=3600, show_spinner=False)
def fetch_info(ticker):
    result = yf.Ticker(ticker + ".NS").info

    if not result.get("marketCap"):
        raise ValueError("Company details are missing.")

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

    return (
        prices,
        company.income_stmt,
        company.balance_sheet,
        company.cashflow
    )


stock = yf.Ticker(symbol + ".NS")

with st.spinner("Collecting company information..."):
    try:
        data, income_statement, balance_sheet, cash_flow = fetch_reports(symbol)
        info = get_info(symbol)

    except Exception as error:
        st.error("We couldn't retrieve the company data.")
        st.caption(f"Technical error: {error}")
        st.stop()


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


def format_statement_value(value, label, currency):
    """Format individual financial statement values with appropriate units."""

    if value is None or pd.isna(value):
        return "Not available"

    label = str(label)
    lower_label = label.lower()

    # Per-share figures
    if "eps" in lower_label or "per share" in lower_label:
        amount = convert_to_inr(value, currency)
        return format_rupees(amount)

    # Share counts
    if "shares" in lower_label or "share issued" in lower_label:
        shares_in_crore = float(value) / 10_000_000
        return f"{format_indian_number(shares_in_crore)} Cr shares"

    # Percentage-related figures
    percentage_terms = [
        "tax rate",
        "margin",
        "growth",
        "yield",
        "percentage",
        "percent"
    ]

    if any(term in lower_label for term in percentage_terms):
        return f"{format_indian_number(float(value) * 100)}%"

    # Ratio-related figures
    if "ratio" in lower_label.split():
        return f"{format_indian_number(value)}x"

    # Ordinary monetary figures
    amount = convert_to_inr(value, currency)

    if amount is None:
        return "Not available"

    return format_money(amount, "INR")


def prepare_statement(statement, currency):
    """Prepare a readable financial statement without changing source data."""

    table = statement.copy()

    formatted_rows = []

    for label, row in table.iterrows():
        formatted_row = {"Financial item": str(label)}

        for column in table.columns:
            value = pd.to_numeric(
                pd.Series([row[column]]),
                errors="coerce"
            ).iloc[0]

            formatted_row[column.strftime("%d %b %Y")] = format_statement_value(
                value,
                label,
                currency
            )

        formatted_rows.append(formatted_row)

    result = pd.DataFrame(formatted_rows)

    result.columns = [
        column.strftime("%d %b %Y")
        if isinstance(column, pd.Timestamp)
        else str(column)
        for column in result.columns
    ]

    return result


def display_statement(statement, currency, title, description):
    if statement is None or statement.empty:
        st.warning("This information is unavailable.")
        return

    st.subheader(title)
    st.caption(description)

    table = prepare_statement(statement, currency)

    st.caption(
        "Amounts in ₹ crore. Per-share figures in ₹. "
        "Share counts in crore shares. Rates and percentages retain their units."
    )

    st.dataframe(
        table,
        width="stretch",
        hide_index=True
    )

    key = title.lower().replace(" ", "_")

    if st.toggle(
        "Understand every financial term",
        key=f"terms_{key}"
    ):
        query = st.text_input(
            "Search for a financial term",
            key=f"search_{key}"
        )

        matches = [
            str(term)
            for term in statement.index
            if query.lower() in str(term).lower()
        ]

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


# ---------- 5. Company figures ----------

latest_price = float(data["Close"].iloc[-1])
latest_date = data.index[-1].strftime("%d %B %Y")

pe = roe = de = None

market_cap = info.get("marketCap")
fcf = info.get("freeCashflow")

market_currency = info.get("currency") or "INR"
financial_currency = (
    info.get("financialCurrency")
    or ("USD" if symbol == "INFY" else "INR")
)


def latest(table, row):
    try:
        return table.loc[row].dropna().iloc[0]
    except Exception:
        return None


if market_cap is None:
    try:
        market_cap = stock.fast_info["marketCap"]
    except Exception:
        pass


profit = latest(income_statement, "Net Income")
equity = latest(balance_sheet, "Stockholders Equity")
debt = latest(balance_sheet, "Total Debt")

# P/E calculation
if market_cap and profit is not None:
    try:
        rupee_profit = convert_to_inr(profit, financial_currency)

        if rupee_profit and rupee_profit > 0:
            market_cap_inr = convert_to_inr(
                market_cap,
                market_currency
            )

            pe = market_cap_inr / rupee_profit

    except Exception:
        pe = None


# ROE
if profit is not None and equity is not None and equity > 0:
    roe = profit / equity


# Debt-to-equity, stored as a percentage for existing warning checks
if debt is not None and equity is not None and equity > 0:
    de = debt / equity * 100


# Free cash flow
if fcf is None:
    fcf = latest(cash_flow, "Free Cash Flow")

# Convert FCF to INR once so that DCF calculations use INR throughout.
if fcf is not None:
    try:
        fcf = convert_to_inr(fcf, financial_currency)
    except Exception:
        fcf = None


# Convert market capitalisation to INR for DCF calculations.
if market_cap is not None:
    try:
        market_cap = convert_to_inr(market_cap, market_currency)
    except Exception:
        market_cap = None

market_currency = "INR"


is_financial = info.get("sector") == "Financial Services"
if is_financial:
    de = fcf = None
    st.warning("This is a financial company. Debt, spare cash and DCF checks are switched off, "
               "and the cash and earnings quality tests below may mislead.")


# ---------- 6. Earnings Quality Analysis data ----------

earnings_quality = earnings_quality_report(
    income_statement,
    balance_sheet,
    cash_flow
)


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


# ---------- 7. Header ----------

st.divider()

st.caption("THE DOSSIER  |  One company, examined in full.")
st.header(selected_company)

st.caption(f"NSE ticker: {symbol}.NS")

st.caption(
    "CURRENCY STANDARD: INDIAN RUPEE (INR). "
    "All monetary figures are presented in ₹ crore unless otherwise specified. "
    "Per-share figures are presented in ₹."
)

st.caption(f"Latest available share-price data: {latest_date}")

if financial_currency == "USD":
    st.caption(
        "USD-denominated financial statement figures are converted into INR "
        "using the latest available USD/INR exchange rate. Historical values "
        "are therefore approximate INR equivalents."
    )


# ---------- 8. Headline numbers and tabs ----------

a, b, c = st.columns(3)

a.metric(
    "Share price",
    format_rupees(latest_price)
)

b.metric(
    "Market value",
    format_money(market_cap)
)

c.metric(
    "P/E ratio",
    "Not available" if pe is None else f"{format_indian_number(pe)}x"
)


with st.expander("Words explained"):
    st.markdown("""
**Share**: one tiny slice of a company.

**Share price**: what one slice costs.

**Market value**: what all the slices cost together.

**P/E**: how many rupees you pay to own ₹1 of yearly profit.

**ROE**: how much profit a company earns from shareholders' money.

**Debt to equity**: borrowed money compared with the owners' own money.

**Free cash flow**: spare money left after paying for what the company needs.

**Reverse DCF**: asking how fast the company must grow to be worth today's price.

**Crore**: one hundred lakh.
""")


verdict_box = st.container(border=True)

overview_tab, health_tab, valuation_tab, statements_tab = st.tabs(
    [
        "Overview",
        "Financial Health",
        "Valuation",
        "Financial Statements"
    ]
)


# ---------- 9. Overview ----------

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


# ---------- 10. Financial health ----------

with health_tab:
    st.subheader("How healthy is the business?")

    st.write(
        "These measurements help us understand how the company "
        "makes profits, uses money and manages borrowing."
    )

    cards = [
        (
            "PRICE TO EARNINGS",
            "P/E ratio",
            "Not available" if pe is None else f"{format_indian_number(pe)}x",
            "How much investors pay for every ₹1 of the company's earnings per share.",
            [
                "**Imagine:** A lemonade stall earns ₹1 in profit for each ownership piece. "
                "If someone pays ₹25 for that piece, its P/E is 25.",
                "**Technical formula:** Share price ÷ Earnings per share.",
                "A high P/E can mean investors expect strong future growth. "
                "It can also mean the share is expensive."
            ]
        ),
        (
            "RETURN ON EQUITY",
            "ROE",
            "Not available" if roe is None else f"{format_indian_number(roe * 100)}%",
            "How much profit a company generates from shareholders' money.",
            [
                "**Imagine:** You give a lemonade stall ₹100. It earns ₹20 in profit. "
                "That is a 20% return on your money.",
                "**Technical formula:** Net income ÷ Shareholders' equity.",
                "ROE helps us understand how effectively a company uses its shareholders' funds."
            ]
        ),
        (
            "DEBT TO EQUITY",
            "Debt-to-equity",
            "Not available" if de is None else f"{format_indian_number(de / 100)}x",
            "How much the company borrows compared with the money belonging to shareholders.",
            [
                "**Imagine:** A stall has ₹100 of its own money and borrows ₹50. "
                "Its debt-to-equity is 0.50.",
                "**Technical formula:** Total debt ÷ Shareholders' equity.",
                "More borrowing can increase financial risk, "
                "but the appropriate level depends on the business."
            ]
        )
    ]

    for column, (heading, label, value, meaning, details) in zip(
        st.columns(3),
        cards
    ):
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
        st.info(
            "Some information is missing. We could not complete every warning check."
        )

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


# ---------- 11. Earnings Quality Analysis ----------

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


# ---------- 12. Cash truth test ----------

with health_tab:
    st.divider()
    st.subheader("Cash truth test")

    st.write(
        "Profit is what the books say was earned. Operating cash flow "
        "is the money that actually came in from daily work."
    )

    try:
        pairs = pd.DataFrame({
            "profit": income_statement.loc["Net Income"],
            "cash": cash_flow.loc["Operating Cash Flow"]
        }).dropna().sort_index()

    except Exception:
        pairs = pd.DataFrame()

    if len(pairs) < 2:
        st.info("Not enough data to run this test.")

    else:
        st.dataframe(
            [
                {
                    "Year ending": f"{date:%b %Y}",
                    "Profit": format_money(row["profit"], financial_currency),
                    "Operating cash flow": format_money(
                        row["cash"],
                        financial_currency
                    ),
                    "Cash per ₹1 of profit": (
                        f"{format_indian_number(row['cash'] / row['profit'])}x"
                        if row["profit"] > 0
                        else "Loss year"
                    )
                }
                for date, row in pairs.iterrows()
            ],
            hide_index=True,
            width="stretch"
        )

        old, new = pairs.iloc[-2], pairs.iloc[-1]

        total_profit = pairs["profit"].sum()
        flagged = False

        if new["profit"] > old["profit"] and new["cash"] < old["cash"]:
            st.warning(
                "Flag: in the latest year, profit went up "
                "but cash from daily work went down."
            )
            flagged = True

        if total_profit > 0 and pairs["cash"].sum() / total_profit < 0.8:
            st.warning(
                "Flag: across these years, less than 0.80x of cash "
                "came in for every ₹1 of profit."
            )
            flagged = True

        if not flagged:
            st.success("Neither cash warning was triggered.")

        st.caption(
            "Source: Yahoo Finance annual income statement (row 'Net Income') "
            "and cash flow statement (row 'Operating Cash Flow'). "
            "The 0.80x limit is our own screening rule. "
            "A flag means look closer, not that something is wrong."
        )


# ---------- 13. Reverse DCF ----------

with valuation_tab:
    st.markdown("**Change the assumptions**")

    required = st.slider(
        "Yearly return you want (%)",
        10,
        16,
        12
    ) / 100

    terminal = st.slider(
        "Growth after year 10 (%)",
        3,
        7,
        5
    ) / 100


def dcf_value(cash, growth):
    """Today's value of 10 years of cash plus everything after."""

    value = 0

    for year in range(1, 11):
        cash *= 1 + growth
        value += cash / (1 + required) ** year

    return (
        value
        + cash * (1 + terminal)
        / (required - terminal)
        / (1 + required) ** 10
    )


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
        st.warning(
            "The implied growth is below -30% a year, "
            "outside this model's range."
        )

    elif dcf_value(fcf, 0.50) < market_cap:
        st.warning(
            "The implied growth is above 50% a year, "
            "outside this model's range."
        )

    else:
        low, high = -0.30, 0.50

        for _ in range(100):
            middle = (low + high) / 2

            if dcf_value(fcf, middle) > market_cap:
                high = middle
            else:
                low = middle

        expected = (low + high) / 2

        st.metric(
            "Annual cash-flow growth implied by this model",
            f"{format_indian_number(expected * 100)}%"
        )

        st.caption(
            "The estimated yearly growth rate needed for the "
            "modelled cash flows to match today's market value."
        )

        col1, col2 = st.columns(2)

        with col1:
            st.metric(
                "Market capitalisation",
                format_money(market_cap)
            )

            st.caption(
                "The total market value of all the company's outstanding shares."
            )

        with col2:
            st.metric(
                "Free cash flow",
                format_money(fcf)
            )

            st.caption(
                "Cash remaining after operating expenses and capital spending."
            )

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


# ---------- 14. Financial statements ----------

with statements_tab:
    st.subheader("Understand the company's financial records")

    st.write(
        "A company has three important financial statements. Together, they help us "
        "understand where its money comes from, where it goes and what the company owns."
    )

    with st.expander("1. Annual Income Statement"):
        st.write(
            "**In simple English:** How much money did the company earn, "
            "spend and keep as profit?"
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
            "**In simple English:** What does the company own, what does it owe, "
            "and what belongs to its shareholders?"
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
            "Technical meaning: A report of cash movements from operating, "
            "investing and financing activities."
        )

        display_statement(
            cash_flow,
            financial_currency,
            "Cash Flow Statement",
            "Operating, investing and financing cash flows."
        )


# ---------- 15. Expectation vs reality ----------

def past_growth(table, row):
    """Yearly growth between the oldest and newest annual report."""

    try:
        values = table.loc[row].dropna().sort_index()

        first = values.iloc[0]
        last = values.iloc[-1]

        years = (
            values.index[-1] - values.index[0]
        ).days / 365.25

        if years < 1.5 or first <= 0 or last <= 0:
            return None

        rate = (last / first) ** (1 / years) - 1

        return rate, (
            f"{values.index[0]:%b %Y} to "
            f"{values.index[-1]:%b %Y}"
        )

    except Exception:
        return None


with valuation_tab:
    st.subheader("Expectation vs reality")

    st.write(
        "What the price expects, next to what the company actually did."
    )

    rows = []

    if expected is not None:
        rows.append({
            "What": "Price expects: spare cash growth, next 10 years",
            "Per year": f"{format_indian_number(expected * 100, 1)}%",
            "Source": "Our reverse DCF (Yahoo Finance data)"
        })

    for label, table, row, report in [
        (
            "Actual: spare cash growth",
            cash_flow,
            "Free Cash Flow",
            "cash flow statement"
        ),
        (
            "Actual: sales growth",
            income_statement,
            "Total Revenue",
            "income statement"
        ),
        (
            "Actual: profit growth",
            income_statement,
            "Net Income",
            "income statement"
        )
    ]:
        result = past_growth(table, row)

        rows.append({
            "What": (
                label
                if result is None
                else f"{label}, {result[1]}"
            ),
            "Per year": (
                "Not available"
                if result is None
                else f"{format_indian_number(result[0] * 100, 1)}%"
            ),
            "Source": f"Yahoo Finance annual {report}, row '{row}'"
        })

    st.dataframe(
        rows,
        hide_index=True,
        width="stretch"
    )

    st.caption(
        "Actual growth is calculated from the company's reported figures. "
        "Monetary figures are presented in ₹ crore elsewhere on this page. "
        "The past covers only a few years, while the price looks 10 years ahead. "
        "Past growth does not promise future growth."
    )


# ---------- 16. Valuation range ----------

with valuation_tab:
    st.subheader("Valuation range")

    st.write(
        "Nobody knows the one true price. So here are three, "
        "based on slower, similar and faster growth."
    )

    history = past_growth(cash_flow, "Free Cash Flow")

    if history is None or fcf is None or not fcf > 0 or not market_cap:
        st.info("Not enough real data to build a range for this company.")

    else:
        base = min(max(history[0], 0.0), 0.15)

        scenarios = [
            ("Slower growth", base - 0.03),
            ("Similar to the past", base),
            ("Faster growth", base + 0.03)
        ]

        for card, (name, growth) in zip(
            st.columns(3),
            scenarios
        ):
            with card.container(border=True):
                estimated_price = (
                    latest_price
                    * dcf_value(fcf, growth)
                    / market_cap
                )

                st.metric(
                    name,
                    format_rupees(estimated_price, 0)
                )

                st.caption(
                    f"Spare cash grows "
                    f"{format_indian_number(growth * 100, 1)}% "
                    "a year for 10 years."
                )

        st.markdown(
            f"**Today's share price: {format_rupees(latest_price, 0)}**"
        )

        st.caption(
            f"Source: Yahoo Finance. Past spare cash growth was "
            f"{format_indian_number(history[0] * 100, 1)}% a year "
            f"({history[1]}); we keep the starting figure between 0% and 15%. "
            f"Our assumptions: {required:.0%} required return and "
            f"{terminal:.0%} growth after year 10. "
            "Changing them changes the values a lot. "
            "This is not a price target or advice."
        )


# ---------- 17. Verdict ----------

with verdict_box:
    st.subheader("The verdict so far")

    actual = past_growth(cash_flow, "Free Cash Flow")

    left, right = st.columns(2)

    left.metric(
        "Spare cash growth the price expects",
        (
            "Not available"
            if expected is None
            else f"{format_indian_number(expected * 100, 1)}% a year"
        )
    )

    right.metric(
        "Spare cash growth actually delivered",
        (
            "Not available"
            if actual is None
            else f"{format_indian_number(actual[0] * 100, 1)}% a year"
        )
    )

    if expected is not None and actual is not None:
        if expected > actual[0]:
            st.warning(
                "The price expects faster growth than the recent past."
            )
        else:
            st.success(
                "The price expects no more than the recent past delivered."
            )

    warnings = [
        text
        for hit, text in [
            (pe is not None and pe > 40, "P/E above 40"),
            (roe is not None and roe < 0.15, "ROE below 15%"),
            (de is not None and de > 100, "debt above owners' money")
        ]
        if hit
    ]

    st.write(
        "Warnings: "
        + (", ".join(warnings) if warnings else "none from the checks we could run.")
    )

    st.caption(
        "A screen based on past reports and your assumptions, not advice."
    )


# ---------- 18. Footer ----------

st.divider()

st.caption(
    "Aurum Ledger is an educational financial research project. Data is retrieved from "
    "Yahoo Finance and may be delayed, incomplete or inaccurate. All calculations and "
    "source figures should be independently checked."
)


# ==========================================================
# 16. DIVIDENDS
# ==========================================================

with overview_tab:

    st.subheader("Dividends")
    st.write("A dividend is money the company shares with its owners, for each share they hold.")

    try:
        paid = stock.dividends
    except Exception:
        paid = None

    if paid is None or paid.empty:
        st.info("No dividend data is available for this company right now.")
    else:
        today = pd.Timestamp.now(tz=paid.index.tz)
        last_year = paid[paid.index > today - pd.DateOffset(years=1)].sum()

        a, b = st.columns(2)
        a.metric("Paid per share, last 12 months", f"₹{last_year:,.2f}")
        b.metric("Dividend yield", f"{last_year / latest_price * 100:.2f}%")
        st.caption("Yield: rupees of dividend in a year for every 100 rupees paid for a share today.")

        fy = paid.index.year + (paid.index.month >= 4)
        yearly = paid.groupby(fy).sum().tail(6)
        this_fy = today.year + (today.month >= 4)
        st.dataframe(
            [{"Financial year": f"FY{y % 100:02d}" + (" (so far)" if y == this_fy else ""),
              "Dividend per share": f"₹{v:,.2f}"} for y, v in yearly.items()],
            hide_index=True, width="stretch",
        )

        try:
            row = pd.DataFrame({
                "paid": cash_flow.loc["Cash Dividends Paid"].abs(),
                "spare": cash_flow.loc["Free Cash Flow"],
            }).dropna().sort_index().iloc[-1]
            if row["spare"] > 0:
                st.markdown(f"**Could spare cash pay for it?** In the year ending {row.name:%b %Y}, the company "
                            f"paid **{row['paid'] / row['spare'] * 100:.0f}** as dividends for every 100 of spare cash.")
                if row["paid"] > row["spare"]:
                    st.warning("Flag: dividends were larger than spare cash that year.")
            else:
                st.warning("Flag: there was no spare cash that year.")
        except Exception:
            st.caption("Cash cover could not be checked: data is missing.")

        st.caption("Source: Yahoo Finance dividend history and annual cash flow statement. "
                   "Payments may include one-time special dividends. Past dividends are not guaranteed.")

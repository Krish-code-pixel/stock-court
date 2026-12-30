
import re
import pandas as pd
import streamlit as st
from knowledge.layout import brief
from knowledge.companies import names, pick
import yfinance as yf

from knowledge.financial_dictionary import find_explanation


# ---------- 1. Page setup ----------

st.set_page_config(page_title="Aurum Ledger", layout="wide")
from knowledge.layout import nav
nav()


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

brief('What is this company?',
      'You cannot judge a price before you know what you are buying.',
      'See what the price asks you to believe in The Price Test.')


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
    st.warning("This is a financial company. Debt and spare cash figures are switched off."
               "")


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

a, b = st.columns(2)
a.metric("Share price", format_rupees(latest_price))
b.metric("Market value", format_money(market_cap))


with st.expander("Words explained"):
    st.markdown("""
**Share**: one tiny slice of a company.

**Share price**: what one slice costs.

**Market value**: what all the slices cost together.

**P/E**: how many rupees you pay to own ₹1 of yearly profit.

**ROE**: how much profit a company earns from shareholders' money.

**Debt to equity**: borrowed money compared with the owners' own money.

**Crore**: one hundred lakh.
""")


overview_tab, health_tab, statements_tab = st.tabs(
    [
        "Overview",
        "Key numbers",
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


# ---------- 18. Footer ----------

st.divider()

st.caption(
    "Aurum Ledger is an educational financial research project. Data is retrieved from "
    "Yahoo Finance and may be delayed, incomplete or inaccurate. All calculations and "
    "source figures should be independently checked."
)

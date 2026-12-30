
import re
import pandas as pd
import streamlit as st
from knowledge.layout import brief
from knowledge.companies import names, pick
import yfinance as yf

from knowledge.earnings_quality import earnings_quality_report


# ---------- 1. Page setup ----------

st.set_page_config(page_title="The Price Test", layout="wide")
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

st.title('The Price Test · Is it costly?')
st.caption("What must come true for today's price?")

brief('What does the price ask you to believe?',
      'A good company can still be a poor purchase at too high a price.',
      'Ask whether the company can really grow that fast.')


# ---------- 2. Companies ----------

with st.sidebar:
    symbol = pick("Company")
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
               "so this page cannot judge it.")


st.header(selected_company)
valuation_tab = st.container()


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


st.divider()
st.caption("Source: Yahoo Finance. A simplified model, not a price target or advice.")

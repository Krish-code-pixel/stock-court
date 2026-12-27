import streamlit as st
import yfinance as yf

st.title("⚖️ Stock Court")
st.write("Pick a company and see the evidence.")

companies = ["TCS", "INFY", "HCLTECH", "WIPRO", "TECHM",
             "LTM", "PERSISTENT", "COFORGE", "MPHASIS", "OFSS"]
symbol = st.selectbox("Choose an IT company", companies)

stock = yf.Ticker(symbol + ".NS")
data = stock.history(period="1y")

if data.empty:
    st.error("No data found. Please try again later.")
    st.stop()

info = stock.info
pe = info.get("trailingPE")
roe = info.get("returnOnEquity")
de = info.get("debtToEquity")

tab1, tab2, tab3 = st.tabs(["📈 Price", "🩺 Health check", "🔮 What the price expects"])

with tab1:
    st.metric("Last closing price", f"₹{data['Close'].iloc[-1]:,.2f}")
    st.caption("A share is a tiny piece of a company. This is what one piece cost.")
    st.line_chart(data["Close"])
    st.caption("The line shows the price over one year. Up means costlier, down means cheaper.")

with tab2:
    with st.container(border=True):
        st.metric("P/E (price tag)", "Not available" if pe is None else f"{pe:.2f}")
        st.write("🍋 A lemonade stall earns ₹1 a year. P/E is how many rupees you pay to own that ₹1 of earning.")

    with st.container(border=True):
        st.metric("ROE (how well it uses money)", "Not available" if roe is None else f"{roe * 100:.2f}%")
        st.write("🌱 You put ₹100 into the stall. ROE is how many rupees it earns for you in a year.")

    with st.container(border=True):
        st.metric("Debt to equity (borrowing)", "Not available" if de is None else f"{de / 100:.2f}")
        st.write("🤝 For every ₹1 of its own money, this is how much the company has borrowed.")

    st.subheader("🚩 Things to look at closely")
    flags = 0
    if pe is not None and pe > 40:
        st.warning("The price tag is high (P/E above 40).")
        flags += 1
    if roe is not None and roe < 0.15:
        st.warning("It earns less than ₹15 a year on ₹100 (low ROE).")
        flags += 1
    if de is not None and de > 100:
        st.warning("It has borrowed more than its own money.")
        flags += 1
    if pe is None or roe is None or de is None:
        st.info("Some data is missing, so not every check was done.")
    elif flags == 0:
        st.success("No red flags in these three checks.")

with tab3:
    market_cap = info.get("marketCap")
    fcf = info.get("freeCashflow")

    if info.get("financialCurrency") == "USD" and fcf is not None:
        rate = yf.Ticker("INR=X").history(period="5d")["Close"].iloc[-1]
        fcf = fcf * rate

    if market_cap is None or fcf is None or fcf <= 0:
        st.info("This cannot be calculated for this company.")
    else:
        low = -0.30
        high = 0.50
        for i in range(100):
            growth = (low + high) / 2
            cash = fcf
            value = 0
            for year in range(1, 11):
                cash = cash * (1 + growth)
                value = value + cash / 1.12 ** year
            value = value + (cash * 1.05 / (0.12 - 0.05)) / 1.12 ** 10
            if value > market_cap:
                high = growth
            else:
                low = growth

        st.metric("Growth needed every year, for 10 years", f"{growth * 100:.1f}%")
        st.write("🎒 Today's price is a promise. This is how fast the company's spare money must grow to keep it.")

        col1, col2 = st.columns(2)
        col1.metric("Price of the whole company", f"₹{market_cap / 10000000:,.0f} cr")
        col2.metric("Spare cash in a year", f"₹{fcf / 10000000:,.0f} cr")
        st.caption("We assume you want to earn 12% a year, and growth slows to 5% after 10 years. cr means crore.")

st.divider()
st.caption("For learning only, not investment advice. Data comes from Yahoo Finance and may be wrong or delayed.")
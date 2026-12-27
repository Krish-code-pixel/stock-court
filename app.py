import streamlit as st
import yfinance as yf

st.title("Stock Court")
companies = ["TCS", "INFY", "HCLTECH", "WIPRO", "TECHM",
             "LTM", "PERSISTENT", "COFORGE", "MPHASIS", "OFSS"]
symbol = st.selectbox("Choose an IT company", companies)

data = yf.Ticker(symbol + ".NS").history(period="1y")

if data.empty:
    st.error("No data found. Check the symbol.")
else:
    st.metric("Last closing price", f"₹{data['Close'].iloc[-1]:,.2f}")
    st.line_chart(data["Close"])
    
    info = yf.Ticker(symbol + ".NS").info
    pe = info.get("trailingPE")
    roe = info.get("returnOnEquity")
    de = info.get("debtToEquity")

    col1, col2, col3 = st.columns(3)

    if pe is None:
        col1.metric("P/E", "Not available")
    else:
        col1.metric("P/E", f"{pe:.2f}")

    if roe is None:
        col2.metric("ROE", "Not available")
    else:
        col2.metric("ROE", f"{roe * 100:.2f}%")

    if de is None:
        col3.metric("Debt to equity", "Not available")
    else:
        col3.metric("Debt to equity", f"{de / 100:.2f}")

    col1.caption("P/E: rupees you pay for ₹1 of yearly profit.")
    col2.caption("ROE: yearly profit made on every ₹100 of owners' money, shown as a %.")
    col3.caption("Debt to equity: rupees borrowed for every ₹1 of owners' money.")

    st.subheader("Red flags")

    flags = 0

    if pe is not None and pe > 40:
        st.warning("High P/E: the price is high compared with profit.")
        flags = flags + 1

    if roe is not None and roe < 0.15:
        st.warning("Low ROE: less than ₹15 profit on ₹100 of owners' money.")
        flags = flags + 1

    if de is not None and de > 100:
        st.warning("High debt: borrowed money is more than owners' money.")
        flags = flags + 1

    if pe is None or roe is None or de is None:
        st.info("Some data is missing, so not every check was done.")
    elif flags == 0:

        st.success("No red flags in these three checks.")

    st.subheader("Reverse DCF")

    market_cap = info.get("marketCap")
    fcf = info.get("freeCashflow")


    if info.get("financialCurrency") == "USD" and fcf is not None:
        rate = yf.Ticker("INR=X").history(period="5d")["Close"].iloc[-1]
        fcf = fcf * rate

    if market_cap is None or fcf is None or fcf <= 0:
        st.info("Reverse DCF cannot be calculated for this company.")
    else:
        st.write(f"Market cap: ₹{market_cap / 10000000:,.0f} crore")
        st.write(f"Free cash flow: ₹{fcf / 10000000:,.0f} crore")

    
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

        st.metric("Growth the price expects, per year", f"{growth * 100:.1f}%")
        st.caption("Free cash flow growth needed for 10 years, if you want a 12% return.")

st.divider()
st.caption("For learning only, not investment advice. Data comes from Yahoo Finance and may be wrong or delayed.")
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
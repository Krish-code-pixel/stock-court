import streamlit as st
import yfinance as yf

st.title("Stock Court")
symbol = st.text_input("NSE symbol", "TCS").strip().upper()

data = yf.Ticker(symbol + ".NS").history(period="1y")

if data.empty:
    st.error("No data found. Check the symbol.")
else:
    st.metric("Last closing price", f"₹{data['Close'].iloc[-1]:,.2f}")
    st.line_chart(data["Close"])
    info = yf.Ticker(symbol + ".NS").info
    pe = info.get("trailingPE")

    if pe is None:
        st.metric("P/E", "Not available")
    else:
        st.metric("P/E", f"{pe:.2f}")

    roe = info.get("returnOnEquity")

    if roe is None:
        st.metric("ROE", "Not available")
    else:
        st.metric("ROE", f"{roe * 100:.2f}%")
        
    de = info.get("debtToEquity")

    if de is None:
        st.metric("Debt to equity", "Not available")
    else:
        st.metric("Debt to equity", f"{de / 100:.2f}")
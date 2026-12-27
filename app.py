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
import streamlit as st
from knowledge.layout import brief, nav
from knowledge.companies import is_financial, pick
from knowledge.facts import load, latest, change, ratio

st.set_page_config(page_title="Tip Check", layout="wide")
nav()

st.title('Tip Check · Is it true?')
st.caption("Heard something? Test the claim before you act on it.")
brief("Is what you heard true?",
      "A confident message can mix facts, opinions and guesses.",
      "A true claim is still not a reason to buy. Test your own reason in Thesis Guard.")

symbol = pick("Which company is the tip about?")
CLAIMS = ["Its profit is growing", "Its sales are growing", "It has almost no debt", "It pays a good dividend",
          "The price doubled in one year", "The price doubled in five years", "It is cheap",
          "It will double soon", "Someone has inside news"]
claims = st.multiselect("What did you hear?", CLAIMS)
if not claims:
    st.info("Choose the claims you heard.")
    st.stop()

if "Someone has inside news" in claims:
    st.error("Be careful. Trading on unpublished company information is illegal, and such messages are often traps.")

try:
    with st.spinner("Checking..."):
        income, balance, cash, prices, value, rate, dividends = load(symbol)
except Exception:
    st.error("The data is not available right now. Please try again later.")
    st.stop()


def judge(claim):
    """(verdict, what the numbers say, source). Verdict is True, False or None."""
    annual = "Yahoo Finance, last two yearly reports"
    price = "Yahoo Finance, share prices"
    if claim in ("Its profit is growing", "Its sales are growing"):
        word, row = ("Profit", "Net Income") if "profit" in claim else ("Sales", "Total Revenue")
        x = change(income, row)
        if x is None:
            return None, f"{word} figures for two comparable years are missing.", annual
        return x > 0, f"{word} changed {x:+.1f}% in the latest year.", annual
    if claim == "It has almost no debt":
        if is_financial(symbol):
            return None, "Debt means something different for banks and lenders.", "Our rule"
        x = ratio(latest(balance, "Total Debt"), latest(balance, "Stockholders Equity"))
        if x is None:
            return None, "Debt or owners' money is missing.", annual
        return x < 0.05, f"Debt is {x:.2f} times owners' money. We call under 0.05 almost none.", annual
    if claim == "It pays a good dividend":
        if dividends is None or dividends.empty:
            return None, "No dividend data was received.", price
        last = dividends[dividends.index > prices.index[-1] - __import__("pandas").DateOffset(years=1)].sum()
        x = last / prices.iloc[-1] * 100
        return bool(x >= 3), f"Dividend yield is {x:.2f}%. We call 3% or more good.", price
    if claim.startswith("The price doubled"):
        years = 1 if "one year" in claim else 5
        start = prices.index[-1] - __import__("pandas").DateOffset(years=years)
        before = prices[:start]
        if before.empty or (start - before.index[-1]).days > 15:
            return None, f"There is not {years} year(s) of price history.", price
        x = prices.iloc[-1] / before.iloc[-1]
        return bool(x >= 2), f"The price is {x:.2f} times what it was.", price
    if claim == "It is cheap":
        profit = latest(income, "Net Income")
        pe = ratio(value, None if profit is None else profit * rate)
        extra = "" if pe is None else f" You pay ₹{pe:.1f} for ₹1 of yearly profit."
        return None, "Cheap is an opinion, not a fact." + extra, "Yahoo Finance, market value and yearly report"
    if claim == "It will double soon":
        return None, "Nobody can verify the future.", "Our rule"
    return None, "We cannot check private or secret information.", "Our rule"


for claim in claims:
    verdict, words, source = judge(claim)
    with st.container(border=True):
        st.caption({True: "TRUE", False: "FALSE", None: "CAN'T VERIFY"}[verdict])
        st.subheader(claim)
        st.write(words)
        st.caption(f"Source: {source}")

st.divider()
st.caption("Facts from past data only. This never says whether to buy or sell.")

import os

import pandas as pd
import streamlit as st
from knowledge.layout import brief

st.set_page_config(page_title="The Debut", layout="wide")
from knowledge.layout import nav
nav()


st.title('The Debut · IPO guide')
st.caption("A new company meets the market. Facts only, no apply or avoid call.")
brief("What are you really being offered?",
      "A newly listed company has no share-price history, so the booklet is your main evidence.",
      "See who gets the money, whether cash matches profit, and read the risks.")
st.subheader("How to read an IPO booklet")
st.write("A DRHP is the first draft of the booklet. The RHP is the newer version used when the IPO opens. "
         "Check these before anything else.")

GUIDE = [
    ("Fresh issue", "New shares. The money goes to the company.",
     "Money has a clear use.", "Use is vague."),
    ("Offer for sale (OFS)", "Old owners sell their shares. The company gets none of this money.",
     "Owners keep a large share after selling.", "Owners or early investors sell a lot."),
    ("Use of money", "What the company will do with fresh money.",
     "Named plans with amounts, like a new factory.", "Much of it is for general purposes."),
    ("Promoters", "The main people who control the company.",
     "They keep a large stake.", "Their stake falls sharply, or shares are pledged for loans."),
    ("Sales and profit", "What came in, and what was left.",
     "Steady growth over several years.", "A sudden jump just before the IPO."),
    ("Cash from daily work", "Real money the business brought in.",
     "Positive and close to profit.", "Negative while profit is positive."),
    ("Debt", "Money borrowed.",
     "Small or falling.", "Large or rising quickly."),
    ("Big customers", "How much depends on a few buyers.",
     "Sales are spread out.", "A few buyers give most sales."),
    ("Related party deals", "Business with the owners' relatives or other firms.",
     "Small and clearly explained.", "Large or hard to understand."),
    ("Court cases and auditor remarks", "Legal fights and problems the checker noted.",
     "Few and minor.", "Serious cases or repeated remarks."),
    ("Price compared with others", "P/E next to similar listed companies.",
     "Not far above similar firms.", "Far higher without a clear reason."),
    ("Risk factors", "The company's own list of what can go wrong.",
     "Risks are specific and you understand them.", "A risk could badly hurt the main business."),
]
for name, meaning, good, careful in GUIDE:
    with st.expander(name):
        st.write(meaning)
        st.markdown(f"**Usually reassuring:** {good}")
        st.markdown(f"**Look closer:** {careful}")
st.caption("General learning points, not SEBI rules and not advice. No single point decides it.")
st.divider()

st.header("IPO board")
if os.path.exists("data/ipos.csv"):
    ipos = pd.read_csv("data/ipos.csv", dtype=str).fillna("")
    today = pd.Timestamp.now(tz="Asia/Kolkata").tz_localize(None).normalize()
    start = pd.to_datetime(ipos["start"], format="mixed", dayfirst=True, errors="coerce")
    end = pd.to_datetime(ipos["end"], format="mixed", dayfirst=True, errors="coerce")
    ipos["status"] = "Open"
    ipos.loc[start > today, "status"] = "Upcoming"
    ipos.loc[end < today, "status"] = "Closed"
    checked = ipos["updated"].max()
    st.caption(f"Last successful update: {checked} (India time).")
    if today - pd.to_datetime(checked) > pd.Timedelta(days=3):
        st.warning("The automatic update has not worked for some days. This list may be incomplete.")
    ipos = ipos.assign(order=end).sort_values("order", ascending=False)
    for tab, status in zip(st.tabs(["Open", "Upcoming", "Closed"]), ["Open", "Upcoming", "Closed"]):
        part = ipos[ipos["status"] == status]
        with tab:
            if part.empty:
                st.write("None in our list.")
            else:
                st.dataframe(part[["name", "type", "price", "start", "end", "times", "times_at"]].rename(columns={
                    "name": "Company", "type": "Series", "price": "Price", "start": "Opens", "end": "Closes",
                    "times": "Times subscribed", "times_at": "Figure read at"}), hide_index=True, width="stretch")
    st.caption("Source: NSE website. Subscription is the last figure we read, which may not be final. "
               "IPOs listed only on BSE are not included.")
else:
    st.info("The IPO list has not been built yet.")

st.divider()
st.header("Case studies from December 2026")
st.caption("Written by hand. These do not update.")
st.header("Transline Technologies")
st.write("Bidding closed: 28 to 30 December 2026. Price: ₹252 to ₹265 a share. An IT company "
         "that works in AI-powered surveillance.")

FACTS = "https://www.transiqueadvisors.com/ipo-benchmarking/transline-technologies-ipo/"
FUNDAMENTALS = "https://ipolytics.in/ipo/transline-technologies-limited-ipo/fundamentals/"
CASH = "https://investedroom.substack.com/p/transline-technologies-ipo-growth"


def point(title, value, words, source):
    with st.container(border=True):
        st.metric(title, value)
        st.write(words)
        st.markdown(f"[Source]({source})")


left, right = st.columns(2)
with left:
    point("Money going to the company", "₹0",
          "All ₹429.07 crore goes to people who already own shares and are selling them.", FACTS)
    point("Price for ₹1 of yearly profit (at ₹265)", "₹33.80",
          "This is the P/E, using profit of the year to March 2026.", FACTS)
with right:
    point("Cash from daily work, April 2023 to March 2026", "-₹125.52 crore",
          "Over the same three years, reported profit was ₹154.08 crore. "
          "Profit was shown, but more cash went out than came in.", CASH)
    point("Sales from the 10 biggest customers", "71.19%",
          "Losing even one big customer could matter a lot.", FUNDAMENTALS)

st.subheader("Three years, in ₹ crore")
st.dataframe(
    [{"Year to March": "2024", "Sales": 225.89, "Profit": 35.47},
     {"Year to March": "2025", "Sales": 371.08, "Profit": 48.33},
     {"Year to March": "2026", "Sales": 488.46, "Profit": 70.28}],
    hide_index=True, width="stretch",
)
st.warning("Latest quarter (April to June 2026): sales ₹46.93 crore and a loss of ₹2.27 crore. "
           "One quarter is not a full year.")
st.markdown(f"[Source for the table and quarter]({FACTS})")

st.subheader("Subscription: how many people want it")
st.write("1.00x means requests equal the shares on offer. 2.00x means twice as many were asked for.")
st.dataframe(
    [
        {"Group": "QIB (without anchor)", "Times": "1.64x", "In simple words": "Big professionals, like mutual funds, banks and insurers."},
        {"Group": "NII / HNI (total)", "Times": "36.42x", "In simple words": "People and firms applying for more than 2 lakh rupees."},
        {"Group": "Retail", "Times": "7.84x", "In simple words": "Everyday people applying for up to 2 lakh rupees."},
        {"Group": "Total", "Times": "12.19x", "In simple words": "All the groups above together."},
    ],
    hide_index=True, width="stretch",
)
st.caption("As of 4:59 pm on 30 December 2026. Check the exchanges for the final figures. "
           "Anchor investors are big professionals who get shares before the IPO opens.")
st.markdown("[Source](https://hdfcsky.com/news/transline-technologies-ipo-subscription-status-day-3) | Check final figures on the NSE or BSE website.")

st.subheader("Grey market premium (GMP)")
st.write("GMP is the extra price people talk about in an unofficial market before the shares are listed. "
         "Nobody officially checks it, so we do not show the number.")

st.divider()
st.header("SME IPO: Conceptia Technologies")
st.write("An SME IPO is a share sale by a small or medium company, on a separate market (here NSE Emerge).")
st.warning("SME shares are usually riskier: the companies are small, and it can be hard to sell the shares later. "
           "The smallest application here is 2,59,200 rupees.")

a, b, c = st.columns(3)
a.metric("Price per share", "₹77 to ₹81")
b.metric("Money going to the company", "₹21.07 crore")
c.metric("P/E after the IPO (at ₹81)", "about 13")
st.caption("All new shares, so the money goes to the company, partly for daily needs and repaying debt.")

st.dataframe(
    [{"Period": "Year to March 2024", "Sales": 68.19, "Profit": 3.13, "Cash from daily work": 4.04},
     {"Period": "Year to March 2025", "Sales": 62.20, "Profit": 1.79, "Cash from daily work": -1.86},
     {"Period": "Year to March 2026", "Sales": 91.78, "Profit": 6.03, "Cash from daily work": 3.68},
     {"Period": "April to June 2026", "Sales": 16.05, "Profit": 1.09, "Cash from daily work": -2.22}],
    hide_index=True, width="stretch",
)
st.caption("In crore rupees. A minus means more cash went out than came in.")
st.write("**Look closer:** cash from daily work was negative in two of these four periods.")
st.markdown("[Source for company figures](https://insights.dsij.in/dsijarticledetail/conceptia-technologies-ipo-opens-today-swan-defence-and-krishna-defence-hold-4550-per-cent-stake-61244)")

st.write("**Subscription:** 1,037.31x in total as of 5:04 pm on 30 December 2026. Check NSE for the final figure.")
st.markdown("[Source for subscription](https://hdfcsky.com/news/conceptia-technologies-ipo-subscription-status-day-3)")

st.divider()
st.header("What these numbers mean")

MEANING = {
    "Transline Technologies": [
        ("Offer for sale", "₹429.07 crore, the whole IPO", "Look closer. The company gets nothing; sellers get the money. Almost all shares sold are from promoters and their group."),
        ("Sales", "₹225.89 to ₹488.46 crore in two years", "Reassuring: sales more than doubled."),
        ("Profit", "₹35.47 to ₹70.28 crore", "Reassuring: profit nearly doubled."),
        ("Cash from daily work", "-₹125.52 crore over three years", "Look closer: profit has not turned into cash."),
        ("Big customers", "Top 10 give 71.19% of sales", "Look closer: losing one could hurt."),
        ("Price (P/E)", "33.80", "You pay ₹33.80 for ₹1 of last year's profit. Compare it with similar firms."),
        ("Latest quarter", "Loss of ₹2.27 crore", "Watch the next results. One quarter is not a trend."),
    ],
    "Conceptia Technologies (SME)": [
        ("Fresh issue", "₹21.07 crore", "Reassuring: money goes to the company, partly to repay debt."),
        ("Sales", "₹68.19, then ₹62.20, then ₹91.78 crore", "Mixed: a fall, then a big jump."),
        ("Profit", "₹1.79 to ₹6.03 crore in the last year", "A sharp jump just before the IPO. Check if it can last."),
        ("Cash from daily work", "Negative in 2 of 4 periods", "Look closer: cash is uneven."),
        ("Debt to equity", "0.61 down to 0.31", "Reassuring: borrowing came down."),
        ("Price (P/E)", "about 13 after the IPO", "Looks lower than Transline, but the businesses and size differ."),
    ],
}

for company, rows in MEANING.items():
    st.subheader(company)
    for name, number, meaning in rows:
        with st.container(border=True):
            left, right = st.columns([1, 2])
            left.markdown(f"**{name}**")
            left.caption(number)
            right.write(meaning)
st.caption("Same sources as above. These are readings of past numbers, not a forecast or advice.")

with st.expander("Words explained"):
    st.markdown("""
**IPO**: the first time a company's shares are offered to everyone.

**Offer for sale**: old owners sell their shares; the company gets no money.

**RHP**: the company's official booklet about the IPO.
""")

st.divider()
st.caption("Figures are from websites quoting the company's RHP, entered by hand on 29 and 30 December 2026 "
           "and not yet checked against the RHP itself. Unofficial grey market prices are not shown. Not investment advice.")

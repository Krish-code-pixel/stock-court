import os

import streamlit as st

st.set_page_config(page_title="Start Here", layout="wide")

from knowledge.layout import nav
nav()

st.html("""<style>
.hero{border-top:2px solid #A8853A;border-bottom:2px solid #A8853A;padding:2.5rem 0;text-align:center}
.hero h1{font-size:3.2rem;margin:0}.hero p{font-size:1.25rem;max-width:44rem;margin:1rem auto 0}
.gold{color:#8A6A12;letter-spacing:.2em;font-size:.8rem}
</style>""")
st.html("""<div class="hero"><div class="gold">AURUM LEDGER</div><h1>Before you pay, make the price prove it.</h1>
<p>A share can look wonderful and still be a poor purchase. We put the price, the profits, the cash and the
promises on the witness stand, and show you the working.</p></div>""")

st.header("Four traps a price chart will not show you")
for column, (title, story) in zip(st.columns(2) * 2, [
    ("A great company at a painful price", "Profit can keep growing while the share goes nowhere, because buyers had already paid for years of growth."),
    ("Profit without money", "A company reports ₹100 crore of profit but collects ₹30 crore of cash. The rest may be stuck with customers."),
    ("A confident promise", "Management speaks of strong growth. Months later, few people go back to compare."),
    ("Your own excitement", "Once you like a share, good news feels important and bad news feels temporary."),
]):
    with column.container(border=True):
        st.subheader(title)
        st.write(story)

st.header("One case, start to finish")
st.caption("Sweet Leaf Ltd is an invented company. Its numbers exist only to show how to think.")
st.write("Its shares have doubled and a friend calls it unstoppable. You are about to buy. Stop and test three things.")
a, b, c = st.columns(3)
a.metric("Price for ₹1 of yearly profit", "₹60")
b.metric("Cash received per ₹1 of profit", "₹0.30")
c.metric("Sales growth a year", "7%")
st.markdown("""
**The price.** ₹60 for ₹1 of profit asks a lot from the future.

**The cash.** Only 30 paise arrived for each rupee reported. Why?

**The growth.** 7% a year may be too slow for such a price.

**What you do now.** You do not need to declare it good or bad. You need answers: are customers paying late,
and what would make sales speed up? Without them, you know the story better than the business.
""")

st.header("What each room is for")
st.write("Start with the question that worries you. You do not need every page.")
ROOMS = [
    ("app.py", "The Dossier", "What is this company?",
     "Its share price, key numbers, three financial statements and dividends.",
     "You know what you are looking at before judging it.", "It rests on Yahoo Finance data."),
    ("pages/12_Price_Test.py", "The Price Test", "What am I actually paying for?",
     "It shows the growth today's price assumes, next to the growth the company delivered.",
     "A share price alone means nothing. This gives it something to be measured against.",
     "It depends on assumptions you can change."),
    ("pages/1_The_Jury.py", "The Council", "Would a different kind of investor disagree with me?",
     "A bargain hunter may reject a company that a growth investor likes. You see which rule causes the split.",
     "You find the assumption your opinion depends on.",
     "These are our simplified rules, not the views of real investors."),
    ("pages/2_Promise_Tracker.py", "The Record", "Did management do what it said?",
     "A forecast of 2% to 5% growth is placed beside the result, with links.",
     "You judge words by outcomes.", "Only a few companies are covered, entered by hand."),
    ("pages/3_Thesis_Killer.py", "The Cross-Examination", "What is wrong with MY reason?",
     "You say it is growing fast. It checks sales and profit and shows where your claim fails.",
     "It attacks your own belief before your money does.", "It tests only the reasons it offers."),
    ("pages/4_Sealed_Verdict.py", "The Sealed Verdict", "Will I move the goalposts later?",
     "Write today that debt must stay low. Upload the file after new results and see whether it held.",
     "Hindsight cannot rewrite what you expected.", "You must keep the file safe."),
    ("pages/5_IPO_Report_Card.py", "The Debut", "Where does the IPO money go?",
     "If old owners are selling, the company may receive nothing from the sale.",
     "You look past the excitement of a launch.", "Company examples are dated and entered by hand."),
    ("pages/7_Forensic_Lab.py", "The Forensic Lab", "Is something hiding in the accounts or the risk?",
     "It asks whether returns beat the cost of money, and how far the share has fallen before.",
     "Analyst methods with the formula on show.", "A flag is a question, never proof of wrongdoing."),
    ("pages/6_Case_File.py", "The Case File", "Can I put the case on one page?",
     "Red flags, what must be true and what could not be checked, ready to download.",
     "You can show your reasoning to someone who will challenge it.", "It is only as complete as the data."),
    ("pages/10_Chambers.py", "The Chambers", "Why did profit change?",
     "Profit rose ₹20 crore. Was it sales, lower costs, other income or tax? These have very different meanings.",
     "You learn what moved, and can look back at what old warnings were followed by.",
     "It explains the arithmetic, not management's reasons."),
    ("pages/8_Market_Map.py", "The Atlas", "What is inside an index?",
     "An index fund may hold the same large company you already own.",
     "You see what a market number is made of.", "Weights are estimates."),
    ("pages/9_Multibaggers.py", "The Multipliers", "Which Indian shares have multiplied?",
     "5.0x means the price became five times as large, a 400% return.",
     "Study what rose, then ask what the business did.", "Delisted companies are missing."),
    ("pages/11_World_Screen.py", "The World Screen", "Which strong businesses have had quiet prices?",
     "Sales and profit grow, debt is low, yet the share is flat. Why?",
     "It gives you a short list to investigate.", "A quiet price does not mean a rise is coming."),
]
for i, (path, name, question, example, benefit, limit) in enumerate(ROOMS):
    if os.path.exists(path):
        with st.expander(f"{question}  |  {name}", expanded=i == 0):
            st.markdown(f"**Example:** {example}\n\n**How it helps you:** {benefit}\n\n**Know its limit:** {limit}")
            st.page_link(path, label=f"Enter {name}")

st.header("Your first ten minutes")
st.markdown("""
1. Pick one company you already believe in.
2. Write one sentence saying why.
3. Read **The Dossier**, then let **The Cross-Examination** challenge that sentence.
4. Write the one question you still cannot answer. Finding it is the point.
""")
st.page_link("app.py", label="Put your first company on trial")
st.caption("Aurum Ledger is for learning. It does not predict prices or tell you to buy or sell. Data can be missing or wrong.")

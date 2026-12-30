import os

import streamlit as st

st.set_page_config(page_title="Start Here", layout="wide")
from knowledge.layout import nav
nav()

st.title("Your money deserves a second look")
st.subheader("A share can be famous, rising and recommended, and still be a costly mistake.")
st.write("Aurum Ledger helps you ask the hard questions before you pay, in simple words, with the working shown.")

st.header("Your path, in order")
st.markdown("""
1. **Check what you heard** with Tip Check.
2. **Know the business** with The Dossier, The Chambers and The Forensic Lab.
3. **Question the price** with The Price Test, The Council and The Record.
4. **Decide with discipline** with The Case File and Thesis Guard.

No tip? Start at step 2. Looking at an IPO? Open The Debut. New to shares? Practise in The Classroom.

**At the end you should have:** your reason, the biggest risk, the unanswered question and a date to check again.
""")
st.caption("People and stories used to explain ideas in this app are made up.")

mistake, story, rooms, how, words = st.tabs(["The big mistake", "One full story", "What each section does", "How to use it", "Simple words"])

with mistake:
    st.header("Losing is easier than winning back")
    a, b, c = st.columns(3)
    a.metric("You put in", "₹1,00,000")
    b.metric("It falls by half", "₹50,000")
    c.metric("Rise needed to get back", "100%")
    st.write("A 50% fall needs a 100% rise. So it pays to ask what can go wrong first.")
    for title, text in [
        ("The price trap", "A good business bought too dearly can give you a poor result."),
        ("The paper profit trap", "Profit is written in the books. Cash is what actually arrived."),
        ("The tip trap", "A confident message is not proof."),
        ("The memory trap", "After buying, we notice good news and forgive bad news."),
    ]:
        with st.container(border=True):
            st.subheader(title)
            st.write(text)

with story:
    st.header("Neha and the Mango Juice Company")
    for step, text in [
        ("1. The excitement", "The share went from ₹100 to ₹200. A friend says it will double again. Neha is ready to buy."),
        ("2. The price", "She pays ₹50 for every ₹1 of yearly profit. The company must do very well to deserve that."),
        ("3. The cash", "Profit is ₹10 crore, but only ₹3 crore of cash came in. Shops have not yet paid."),
        ("4. The reason", "Neha wrote: sales are growing fast. They grew 4%. Her reason does not hold."),
        ("5. The decision", "She now has two clear questions: when will shops pay, and what will lift sales? She waits for answers."),
    ]:
        st.subheader(step)
        st.write(text)
    st.success("We cannot know where the price will go. Neha now knows what she is betting on.")

STEPS = [('Step 1 · Check what you heard', [('pages/14_Tip_Check.py', 'Tip Check', 'Is it true?', 'Which claims in a tip the figures support.', 'Drop the hype and learn the business.')]), ('Step 2 · Know the business', [('app.py', 'The Dossier', 'Company facts', 'What it earns, owns and owes.', 'Note anything that surprises you.'), ('pages/10_Chambers.py', 'The Chambers', 'Profit changes and watch list', 'Why profit moved, plus your holdings and watch list.', 'Ask whether the change can repeat.'), ('pages/7_Forensic_Lab.py', 'The Forensic Lab', 'Health and risk', 'Deeper tests and how far the price has fallen before.', 'Write down every warning.')]), ('Step 3 · Question the price', [('pages/12_Price_Test.py', 'The Price Test', 'Is it costly?', "The growth today's price assumes.", 'Decide whether that growth is believable.'), ('pages/1_The_Jury.py', 'The Council', 'Other investing views', 'Which style of rule rejects the company.', 'Answer the strongest objection.'), ('pages/2_Promise_Tracker.py', 'The Record', 'Promises and results', 'What management said and what happened.', 'Judge how much to trust forecasts.')]), ('Step 4 · Decide with discipline', [('pages/6_Case_File.py', 'The Case File', 'One-page summary', 'Red flags, unknowns and comparison.', 'List what you still cannot answer.'), ('pages/13_Thesis_Guard.py', 'Thesis Guard', 'Test and lock my reason', 'A challenge to your reason and a dated record.', 'Return after new results and check it.')]), ('Buying a new share', [('pages/5_IPO_Report_Card.py', 'The Debut', 'IPO guide', 'Who gets the money and what can go wrong.', 'Read the official booklet.')]), ('Learn and discover', [('pages/15_Classroom.py', 'The Classroom', 'Practise judging', 'Your guesses checked against evidence.', 'Revisit what you got wrong.'), ('pages/8_Market_Map.py', 'The Atlas', 'Inside an index', 'The companies behind a market number.', 'Check what you already own.'), ('pages/9_Multibaggers.py', 'The Multipliers', 'Past big winners', 'Shares that multiplied and over what time.', 'Check whether the business grew too.'), ('pages/11_World_Screen.py', 'The World Screen', 'Shares to study', 'Healthy figures with a quiet price.', 'Take one name back to Step 2.')])]
with rooms:
    st.header("Every section and its one job")
    for title, pages in STEPS:
        st.subheader(title)
        for path, name, what, get, then in pages:
            if os.path.exists(path):
                with st.container(border=True):
                    st.markdown(f"**{name} · {what}**")
                    st.write(f"You get: {get}")
                    st.write(f"Then: {then}")
                    st.page_link(path, label=f"Open {name}")

with how:
    st.header("Ten minutes, one company")
    for step, text, path in [
        ("Choose", "Pick a company you like. Write why in one line.", None),
        ("Understand", "Read The Dossier. Note anything that surprises you.", "app.py"),
        ("Question the price", "Ask if the growth it assumes is believable.", "pages/12_Price_Test.py"),
        ("Challenge yourself", "Test your reason and lock it.", "pages/13_Thesis_Guard.py"),
        ("Write the unknown", "What can you still not answer? Find out before paying.", None),
    ]:
        with st.container(border=True):
            st.subheader(step)
            st.write(text)
            if path and os.path.exists(path):
                st.page_link(path, label="Do this now")

with words:
    for term, meaning in [
        ("Share", "A small slice of a company."),
        ("Profit", "What is left after costs."),
        ("Cash flow", "Money that actually moved in or out."),
        ("Debt", "Money the company borrowed."),
        ("P/E", "Rupees you pay for ₹1 of yearly profit."),
        ("IPO", "The first sale of a company's shares to the public."),
        ("Index", "A chosen group of shares tracked together."),
    ]:
        st.markdown(f"**{term}:** {meaning}")

st.divider()
st.caption("For learning, not buy or sell advice. Data can be missing or wrong. No tool removes the risk of loss.")

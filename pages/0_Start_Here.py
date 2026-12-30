import streamlit as st

st.set_page_config(page_title="Start Here", layout="wide")

for path, label in [
    ("pages/0_Start_Here.py", "Start Here"), ("app.py", "The Dossier"),
    ("pages/1_The_Jury.py", "The Council"), ("pages/2_Promise_Tracker.py", "The Record"),
    ("pages/3_Thesis_Killer.py", "The Cross-Examination"), ("pages/4_Sealed_Verdict.py", "The Sealed Verdict"),
    ("pages/5_IPO_Report_Card.py", "The Debut"), ("pages/7_Forensic_Lab.py", "The Forensic Lab"),
    ("pages/8_Market_Map.py", "The Atlas"), ("pages/9_Multibaggers.py", "The Multipliers"),
    ("pages/6_Case_File.py", "The Case File"),
]:
    st.sidebar.page_link(path, label=label)

st.title("Start Here")
st.caption("Aurum Ledger: where every price must prove itself.")

st.header("The problem")
st.write("Before buying a share, you should know what you are paying for. The answers sit in long reports "
         "full of hard words, and a rising price or a confident tip tells you very little.")

st.header("How we make it easier")
for column, (title, words) in zip(st.columns(3), [
    ("Plain words", "Technical measures stay, with a simple explanation beside them."),
    ("Evidence both ways", "The app looks for what could be wrong, not only what looks good."),
    ("Open working", "Sources, limits and missing data are shown so you can check for yourself."),
]):
    with column.container(border=True):
        st.subheader(title)
        st.write(words)

st.header("Your first five minutes")
st.markdown("""
1. Open **The Dossier** and search for a company you know.
2. Read the verdict box, then anything marked as a warning.
3. Write down why you like the company.
4. Open **The Cross-Examination** and test those reasons.
5. Download **The Case File** to keep what you found.
""")

st.header("Which page answers your question?")
for path, name, question, how in [
    ("app.py", "The Dossier", "What is this company, and what does its price expect?", "Search a company and move through the tabs."),
    ("pages/1_The_Jury.py", "The Council", "Would different investing styles like it?", "Pick your company and others to compare."),
    ("pages/2_Promise_Tracker.py", "The Record", "Did management do what it said?", "Open a company tab. Only a few IT companies are covered."),
    ("pages/3_Thesis_Killer.py", "The Cross-Examination", "What argues against my reason?", "Pick a company and tick why you like it."),
    ("pages/4_Sealed_Verdict.py", "The Sealed Verdict", "Will my reason still hold later?", "Write it, download the file, and upload it after new results."),
    ("pages/5_IPO_Report_Card.py", "The Debut", "What am I being offered in an IPO?", "Read the guide. Company examples are entered by hand and dated."),
    ("pages/7_Forensic_Lab.py", "The Forensic Lab", "What do deeper tests show?", "Choose a company, then a tab. Open the working."),
    ("pages/6_Case_File.py", "The Case File", "What is the whole case on one page?", "Pick a company, or compare two."),
]:
    with st.container(border=True):
        left, right = st.columns([3, 1])
        left.markdown(f"**{question}**")
        left.caption(how)
        right.page_link(path, label=f"Open {name}")

st.header("Hard words")
for term, meaning in [
    ("P/E", "Rupees paid for ₹1 of yearly profit."),
    ("ROE", "Yearly profit earned on ₹100 of the owners' money."),
    ("Debt to equity", "Borrowed money compared with the owners' money."),
    ("Free cash flow", "Cash left after running the business and buying long-term items."),
    ("Reverse DCF", "The growth needed to justify today's price, under stated assumptions."),
]:
    st.markdown(f"**{term}:** {meaning}")

st.header("What this app cannot do")
st.warning("It does not tell you to buy or sell, or predict prices. Yahoo Finance data can be missing, late or wrong. "
           "Warning limits are our own simple rules, and many tests do not suit banks or insurers. "
           "Check important figures in the company's own reports.")

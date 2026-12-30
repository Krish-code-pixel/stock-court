import streamlit as st
from knowledge.layout import brief, tally

st.set_page_config(page_title="The Record", layout="wide")

st.sidebar.page_link("pages/0_Start_Here.py", label="Start Here")
st.sidebar.page_link("app.py", label="The Dossier")
st.sidebar.page_link("pages/1_The_Jury.py", label="The Council")
st.sidebar.page_link("pages/2_Promise_Tracker.py", label="The Record")
st.sidebar.page_link("pages/3_Thesis_Killer.py", label="The Cross-Examination")
st.sidebar.page_link("pages/4_Sealed_Verdict.py", label="The Sealed Verdict")
st.sidebar.page_link("pages/5_IPO_Report_Card.py", label="The Debut")
st.sidebar.page_link("pages/7_Forensic_Lab.py", label="The Forensic Lab")
st.sidebar.page_link("pages/8_Market_Map.py", label="The Atlas")
st.sidebar.page_link("pages/9_Multibaggers.py", label="The Multipliers")
st.sidebar.page_link("pages/6_Case_File.py", label="The Case File")

st.title("The Record")
st.caption("What management said, next to what happened.")
brief("Does management do what it says?",
      "A track record helps you judge how much weight to give the next promise.",
      "Compare the first promise with any later changes to it.")
st.write("FY26 means April 2025 to March 2026. 'Constant currency' means growth "
         "without the effect of changing exchange rates.")

INFY_PROMISE = "https://www.sec.gov/Archives/edgar/data/1067491/000106749125000008/exv99w02.htm"
INFY_RESULT = "https://www.sec.gov/Archives/edgar/data/0001067491/000106749126000018/exv99w05.htm"
HCL_PROMISE = "https://www.hcltech.com/en-us/press-releases/hcltech-delivers-another-year-industry-leading-growth"
HCL_RESULT = "https://www.hcltech.com/sites/default/files/documents/investor-reports/hcltech-q4-fy26-investor-release.pdf"
HCL_NEXT = "https://www.outlookbusiness.com/corporate/client-woes-drag-hcltechs-q4-show-macro-uncertainty-clouds-fy27-guidance"
TCS_PROMISE = "https://www.bseindia.com/xml-data/corpfiling/AttachHis/56f7fbb9-5cf4-49e1-95ef-62af7ad2a999.pdf"

RECORD = {
    "Infosys": [
        {"said": "April 2025: FY26 sales will grow 0% to 3%.",
         "happened": "Sales grew 3.1%.",
         "status": "Met",
         "note": "Slightly above the top of the range. The forecast was raised during the year.",
         "links": [("The promise", INFY_PROMISE), ("The result", INFY_RESULT)]},
        {"said": "April 2026: FY27 sales will grow 1.5% to 3.5%.",
         "happened": "The year is not over.",
         "status": "Waiting",
         "note": "This is the first forecast. Check for later changes.",
         "links": [("The promise", INFY_RESULT)]},
    ],
    "HCLTech": [
        {"said": "April 2025: FY26 sales will grow 2% to 5%.",
         "happened": "Sales grew 3.9%.",
         "status": "Met",
         "note": "Met the first forecast. It was later raised to 4.0% to 4.5%, and 3.9% was just below that.",
         "links": [("The promise", HCL_PROMISE), ("The result", HCL_RESULT)]},
        {"said": "April 2026: FY27 sales will grow 1% to 4%.",
         "happened": "The year is not over.",
         "status": "Waiting",
         "note": "This is the first forecast. Check for later changes.",
         "links": [("The promise (news report)", HCL_NEXT)]},
    ],
    "Wipro": [
        {'said': 'January to March 2026: IT services sales will change 0% to 2% from the quarter before.', 'happened': 'They grew 0.2%.', 'status': 'Met', 'note': 'Near the bottom of the range.', 'links': [('The promise', 'https://www.sec.gov/Archives/edgar/data/1123799/000119312526018114/d848143dex991.htm'), ('The result', 'https://www.sec.gov/Archives/edgar/data/1123799/000119312526161792/d92697dex991.htm')]},
        {'said': 'April to June 2026: IT services sales will change -2% to 0%.', 'happened': 'They fell 1.2%.', 'status': 'Met', 'note': 'Inside the range, but the promise itself allowed a fall.', 'links': [('The promise', 'https://www.sec.gov/Archives/edgar/data/1123799/000119312526161792/d92697dex991.htm'), ('The result', 'https://www.sec.gov/Archives/edgar/data/0001123799/000119312526312481/d29463dex991.htm')]},
        {'said': 'July to September 2026: IT services sales will change -1.5% to 0.5%.', 'happened': 'They were flat (0.0%).', 'status': 'Met', 'note': 'Inside the range.', 'links': [('The promise', 'https://www.sec.gov/Archives/edgar/data/0001123799/000119312526312481/d29463dex991.htm'), ('The result', 'https://www.sec.gov/Archives/edgar/data/0001123799/000119312526426841/d188224dex991.htm')]},
        {'said': 'October to December 2026: IT services sales will change -1.5% to 0.5%.', 'happened': 'The result is not out yet.', 'status': 'Waiting', 'note': 'All Wipro figures are in constant currency.', 'links': [('The promise', 'https://www.sec.gov/Archives/edgar/data/0001123799/000119312526426841/d188224dex991.htm')]},
    ],
    "TCS": [
        {"said": "FY26: sales outside India will grow faster than in FY25 (about 0.7%).",
         "happened": "Broker reports put it at about 0.1% to 0.5%, below 0.7%.",
         "status": "Missed",
         "note": "Based on analyst reports, not a company filing we checked. The two reports differ slightly, but both are below 0.7%.",
         "links": [("The promise (call transcript)", TCS_PROMISE), ("Result: ICICI Securities", "https://img.etimg.com/photo/130162309.cms"), ("Result: Motilal Oswal", "https://dsijpub.s3.ap-south-1.amazonaws.com/productAttachment/premarketreports/MORNING_INDIA-20260410-MOSL-MI-PG030.pdf")]},
    ],
}

states = [x["status"] for items in RECORD.values() for x in items]
st.caption(f"All companies together. Passed = promise met. Look closer = missed. Unknown = still waiting.")
tally(st.empty(), states.count("Met"), states.count("Missed"), states.count("Waiting"))

for tab, (company, promises) in zip(st.tabs(list(RECORD)), RECORD.items()):
    with tab:
        for p in promises:
            with st.container(border=True):
                st.caption(p["status"].upper())
                left, right = st.columns(2)
                left.markdown(f"**Said**\n\n{p['said']}")
                right.markdown(f"**Happened**\n\n{p['happened']}")
                st.caption(p["note"])
                st.markdown("  |  ".join(f"[{name}]({url})" for name, url in p["links"]))

st.divider()
st.caption("Entered by hand from the linked sources; last reviewed December 2026. "
           "For learning only, not investment advice.")

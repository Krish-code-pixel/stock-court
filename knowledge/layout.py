import os

import streamlit as st


GROUPS = [
    ("Begin", [("pages/0_Start_Here.py", "Start Here")]),
    ("Judge one company", [("app.py", "The Dossier"), ("pages/12_Price_Test.py", "The Price Test"),
                           ("pages/3_Thesis_Killer.py", "The Cross-Examination"),
                           ("pages/7_Forensic_Lab.py", "The Forensic Lab"), ("pages/10_Chambers.py", "The Chambers"),
                           ("pages/6_Case_File.py", "The Case File")]),
    ("Get a second opinion", [("pages/1_The_Jury.py", "The Council"), ("pages/2_Promise_Tracker.py", "The Record")]),
    ("Hold yourself to account", [("pages/4_Sealed_Verdict.py", "The Sealed Verdict"),
                                  ("pages/5_IPO_Report_Card.py", "The Debut")]),
    ("Explore the market", [("pages/8_Market_Map.py", "The Atlas"), ("pages/9_Multibaggers.py", "The Multipliers"),
                            ("pages/11_World_Screen.py", "The World Screen")]),
]

STYLE = """<style>
h1 {letter-spacing:.01em; border-bottom:1px solid #A8853A; padding-bottom:.4rem}
[data-testid="stSidebar"] {border-right:1px solid #A8853A}
[data-testid="stMetric"] {border-top:2px solid #A8853A; padding-top:.6rem}
[data-baseweb="tab-list"] {gap:2rem}
.group {color:#8A6A12; font-size:.72rem; letter-spacing:.16em; text-transform:uppercase; margin-top:.8rem}
</style>"""


def nav():
    """One sidebar and one look for every page."""
    st.html(STYLE)
    st.sidebar.html(STYLE)
    for title, pages in GROUPS:
        st.sidebar.html(f'<div class="group">{title}</div>')
        for path, label in pages:
            if os.path.exists(path):
                st.sidebar.page_link(path, label=label)


def brief(question, why, check_next):
    """The same opening box on every page."""
    with st.container(border=True):
        st.subheader(question)
        st.markdown(f"**Why it matters:** {why}")
        st.markdown(f"**Check next:** {check_next}")


def tally(place, passed, closer, unknown):
    """Counts only. No score and no buy or sell call."""
    with place.container():
        a, b, c = st.columns(3)
        a.metric("Passed", passed)
        b.metric("Look closer", closer)
        c.metric("Unknown", unknown)

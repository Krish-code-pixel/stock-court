import inspect
import os

import streamlit as st


GROUPS = [('Begin', [('pages/0_Start_Here.py', 'Start Here · Your guide')]), ('Step 1 · Check what you heard', [('pages/14_Tip_Check.py', 'Tip Check · Is it true?')]), ('Step 2 · Know the business', [('app.py', 'The Dossier · Company facts'), ('pages/10_Chambers.py', 'The Chambers · Profit changes and watch list'), ('pages/7_Forensic_Lab.py', 'The Forensic Lab · Health and risk')]), ('Step 3 · Question the price', [('pages/12_Price_Test.py', 'The Price Test · Is it costly?'), ('pages/1_The_Jury.py', 'The Council · Other investing views'), ('pages/2_Promise_Tracker.py', 'The Record · Promises and results')]), ('Step 4 · Decide with discipline', [('pages/6_Case_File.py', 'The Case File · One-page summary'), ('pages/13_Thesis_Guard.py', 'Thesis Guard · Test and lock my reason')]), ('Buying a new share', [('pages/5_IPO_Report_Card.py', 'The Debut · IPO guide')]), ('Learn and discover', [('pages/15_Classroom.py', 'The Classroom · Practise judging'), ('pages/8_Market_Map.py', 'The Atlas · Inside an index'), ('pages/9_Multibaggers.py', 'The Multipliers · Past big winners'), ('pages/11_World_Screen.py', 'The World Screen · Shares to study')])]

STYLE = """<style>
[data-testid="stMainBlockContainer"] {max-width:1100px; margin:0 auto; padding:4rem 3rem 4rem}
h1 {letter-spacing:.01em; border-bottom:1px solid #A8853A; padding-bottom:.9rem !important; margin-bottom:1.4rem !important}
h2 {margin-top:1.6rem !important; padding-bottom:.6rem !important}
h3 {padding-top:.4rem !important; padding-bottom:.6rem !important}
hr {margin:2.2rem 0 1.4rem !important}
[data-testid="stSidebar"] {border-right:1px solid #A8853A}
[data-testid="stMetric"] {border-top:2px solid #A8853A; padding-top:1.1rem; margin-top:.4rem}
[data-testid="stMetricLabel"] {margin-bottom:.35rem}
[data-testid="stVerticalBlockBorderWrapper"] {margin-bottom:.4rem}
[data-baseweb="tab-list"] {gap:2.2rem}
[data-baseweb="tab-panel"] {padding-top:1.4rem !important}
.group {color:#8A6A12; font-size:.72rem; letter-spacing:.16em; text-transform:uppercase;
        border-top:1px solid #D9C9A0; margin-top:1.2rem; padding-top:.9rem}
/* gold scroll bar */
[data-testid="stSidebarContent"] {overflow-y:scroll !important}
[data-testid="stSidebarContent"]::-webkit-scrollbar {width:10px}
[data-testid="stSidebarContent"]::-webkit-scrollbar-track {background:#E8E0CF}
[data-testid="stSidebarContent"]::-webkit-scrollbar-thumb {
    background:linear-gradient(180deg,#D9BC72,#8A6A12); border-radius:10px; border:2px solid #E8E0CF}
[data-testid="stSidebarContent"]::-webkit-scrollbar-thumb:hover {background:#6F540C}
@supports not selector(::-webkit-scrollbar) {
    [data-testid="stSidebarContent"] {scrollbar-width:thin; scrollbar-color:#A8853A #E8E0CF}
}
[data-testid="stSidebar"] .group {margin-top:.4rem; padding-top:.6rem}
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


# page file: (the problem, doing it yourself, what you walk away with)
CASES = {
    "app": ("You know a company's name and share price, but not the business behind them.",
            "Open several long reports and work out what each line means.",
            "A plain picture of health, cash and records, with hard terms explained."),
    "12_Price_Test": ("A fine company can be a poor purchase if the price already expects too much.",
            "Build a cash-flow model in a spreadsheet and solve it backwards.",
            "The growth today's price assumes, to compare with what really happened."),
    "7_Forensic_Lab": ("Reported profit can hide weak returns, money stress or odd accounting.",
            "Gather many figures and apply several analyst formulas by hand.",
            "Questions worth asking, each with its working. A flag is not proof."),
    "10_Chambers": ("Profit rose, but you do not know whether the business actually improved.",
            "Compare two years line by line and do the subtraction.",
            "How much came from sales, costs, other income and tax."),
    "6_Case_File": ("Your evidence is scattered, so weak points are easy to forget.",
            "Copy figures, sources and gaps into your own report.",
            "One page you can keep, share and defend."),
    "14_Tip_Check": ("A message says to buy, and you cannot tell fact from hype.",
            "Search for each claim and check the figures yourself.",
            "True, false or cannot verify for each claim."),
    "1_The_Jury": ("You judge by one favourite measure and miss what it ignores.",
            "Apply several sets of rules to the same figures.",
            "The exact rule on which a different investing style would reject it."),
    "2_Promise_Tracker": ("Confident forecasts are easy to hear and easy to forget.",
            "Find old statements and match them with later results.",
            "What was said beside what happened, for the companies covered."),
    "13_Thesis_Guard": ("After buying, it is tempting to change your reason to fit the news.",
            "Write your tests down and remember to check them later.",
            "A challenge today and a dated record to test yourself against."),
    "5_IPO_Report_Card": ("IPO excitement hides who receives your money and what can go wrong.",
            "Search a very long booklet for the few points that matter.",
            "A checklist, plus dated examples for selected IPOs."),
    "15_Classroom": ("Reading answers can feel like understanding, until you must judge alone.",
            "Find a case, write your guess and check it honestly.",
            "Your guesses marked against the evidence, and a worksheet."),
    "8_Market_Map": ("You see an index rise or fall without knowing what is inside it.",
            "Collect member lists and estimate which companies matter most.",
            "Members of major indices, with estimated weights for Indian ones."),
    "9_Multibaggers": ("Stories of huge winners circulate without the full list or time period.",
            "Calculate past returns for thousands of shares.",
            "Indian shares that multiplied, as a starting point to study why."),
    "11_World_Screen": ("A strong business with a quiet price is hard to spot among hundreds.",
            "Check each company's figures and price one at a time.",
            "A short list to investigate, not a promise of a rise."),
}


# page file: (the costly mistake, a tiny invented example)
STORIES = {
    "app": ("Buying a name, not a business", "Asha buys a famous company. She never sees that its debt doubled. A known name is not a health check."),
    "12_Price_Test": ("Right company, wrong price", "Ravi pays ₹60 for each ₹1 of profit. Profit grows by half, but buyers now pay only ₹30. His ₹60 becomes ₹45."),
    "7_Forensic_Lab": ("Trusting profit alone", "A shop books ₹100 of profit but collects ₹30 in cash. The rest is still a promise from customers."),
    "10_Chambers": ("Cheering the wrong profit", "Profit rises ₹20. But ₹18 came from selling old land. The daily business added only ₹2."),
    "6_Case_File": ("Remembering only the good", "Meera recalls the growth and forgets the debt. One page puts both in front of her."),
    "14_Tip_Check": ("Acting on a forwarded message", "The message says: sales are booming. The yearly report shows sales up 2%."),
    "1_The_Jury": ("Looking through one lens", "A company passes the growth test and fails the price test. Looking at growth alone hides this."),
    "2_Promise_Tracker": ("Believing the speech", "A manager promises 15% growth. A year later it is 4%. Who went back to check?"),
    "13_Thesis_Guard": ("Changing your story", "You bought for growth. Growth stops, and you say it is now a long-term holding."),
    "5_IPO_Report_Card": ("Missing where the money goes", "A ₹500 crore sale is all old shares. The company itself receives nothing."),
    "15_Classroom": ("Thinking you understand", "Reading an answer feels easy. Guess first, and you find what you really know."),
    "8_Market_Map": ("Buying the same thing twice", "You own a bank share. Your index fund owns it too. More of your money rides on one bank than you thought."),
    "9_Multibaggers": ("Chasing yesterday's winner", "A share went from ₹100 to ₹1,000. Buying now does not give you that past rise."),
    "11_World_Screen": ("Calling every quiet share cheap", "Good figures, flat price. It may be overlooked, or buyers may see trouble ahead."),
}


def brief(question, why, check_next):
    """The same short opening on every page."""
    page = os.path.splitext(os.path.basename(inspect.stack()[1].filename))[0]
    with st.container(border=True):
        st.subheader(question)
        if page in STORIES:
            mistake, story = STORIES[page]
            st.markdown(f"**The costly mistake: {mistake}**")
            st.write(story)
        with st.expander("How this page helps you"):
            if page in CASES:
                problem, by_hand, result = CASES[page]
                st.markdown(f"**The problem:** {problem} {why}")
                st.markdown(f"**On your own:** {by_hand}")
                st.markdown(f"**What you get here:** {result}")
            else:
                st.write(why)
            st.markdown(f"**Do this next:** {check_next}")


def tally(place, passed, closer, unknown):
    """Counts only. No score and no buy or sell call."""
    with place.container():
        a, b, c = st.columns(3)
        a.metric("Passed", passed)
        b.metric("Look closer", closer)
        c.metric("Unknown", unknown)

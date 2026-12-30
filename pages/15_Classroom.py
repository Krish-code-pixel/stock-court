import streamlit as st
from knowledge.layout import brief, nav
from knowledge.companies import is_financial, names, pick
from knowledge.facts import load, latest, change, ratio

st.set_page_config(page_title="The Classroom", layout="wide")
nav()

st.title('The Classroom · Practise judging')
st.caption("Make your call first. Then see the evidence.")
brief("Can you judge a company yourself?",
      "Guessing before looking shows what you assume.",
      "For every wrong guess, open the statements in The Dossier and find out why.")

symbol = pick("Company to investigate")
if is_financial(symbol):
    st.info("This exercise is not designed for banks or lenders. Choose another company.")
    st.stop()

QUESTIONS = [
    "Did sales grow in the latest year?",
    "Did profit grow in the latest year?",
    "Did daily work bring in at least as much cash as the profit?",
    "Is debt below half of the owners' money?",
]

with st.form(f"case_{symbol}"):
    st.subheader("Step 1: your guesses")
    guesses = [st.radio(q, ["Yes", "No"], index=None, horizontal=True, key=f"q{i}_{symbol}")
               for i, q in enumerate(QUESTIONS)]
    why = st.text_area("Step 2: what do you think is this company's biggest strength or worry, and why?")
    sent = st.form_submit_button("Show the evidence")

if sent and (None in guesses or not why.strip()):
    st.warning("Answer all four questions and write your reason first.")
elif sent:
    try:
        income, balance, cash, *_ = load(symbol)
    except Exception:
        st.error("The data is not available right now. Please try again later.")
        st.stop()
    sales, profit = change(income, "Total Revenue"), change(income, "Net Income")
    covered = ratio(latest(cash, "Operating Cash Flow"), latest(income, "Net Income"))
    debt = ratio(latest(balance, "Total Debt"), latest(balance, "Stockholders Equity"))
    answers = [
        (None if sales is None else sales > 0, f"Sales changed {sales:+.1f}%." if sales is not None else ""),
        (None if profit is None else profit > 0, f"Profit changed {profit:+.1f}%." if profit is not None else ""),
        (None if covered is None else covered >= 1, f"₹{covered:.2f} of cash came in per ₹1 of profit." if covered is not None else ""),
        (None if debt is None else debt < 0.5, f"Debt is {debt:.2f} times owners' money." if debt is not None else ""),
    ]
    right = total = 0
    lines = [f"Case: {names()[symbol]}"]
    st.subheader("Step 3: the evidence")
    for question, guess, (truth, words) in zip(QUESTIONS, guesses, answers):
        if truth is None:
            result = "Data missing"
        else:
            total += 1
            ok = (guess == "Yes") == truth
            right += ok
            result = "You were right" if ok else "Look again"
        st.markdown(f"**{result}**: {question} {words}")
        lines.append(f"{question} Guess: {guess}. {result}. {words}")
    st.metric("Guesses that matched", f"{right} of {total}")
    st.write("Step 4: does your reason still stand? Edit the downloaded sheet and add your answer.")
    lines += ["", "My reason before seeing the evidence: " + why, "", "What I think now:",
              "", "Source: Yahoo Finance yearly reports."]
    st.download_button("Download my worksheet", "\n".join(lines), file_name=f"case_{symbol}.txt")

st.divider()
st.caption("Your written reason is not graded by the app; share it with a teacher or friend. Not investment advice.")

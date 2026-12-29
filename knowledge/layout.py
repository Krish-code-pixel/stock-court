import streamlit as st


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

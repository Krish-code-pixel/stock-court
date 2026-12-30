# Aurum Ledger

**Where every price must prove itself.**

A research app that explains Indian companies and their share prices in plain English, while keeping the technical detail.

**Live app:** https://stock-court-krish.streamlit.app

## What each page answers

| Page | Question |
|---|---|
| Start Here | How do I use this? |
| Company Overview | What does this price expect? |
| Second Opinions | Would different investing styles like it? |
| Promises vs Results | Did management do what it said? |
| The Cross-Examination | What argues against my reason? |
| The Sealed Verdict | Does my reason still hold later? |
| IPO Guide | What should I know about an IPO? |
| Health & Risk | What do deeper accounting and risk tests show? |
| One-Page Report | What is the case on one page? |
| Market Indices | What is in the major market indices? |
| Past Big Winners | Which shares at least doubled? |

## Built with
Python, Streamlit, pandas, yfinance and GitHub Actions.

## Limits
- Yahoo Finance data can be missing, late or wrong.
- Index weights are estimates, not official weights.
- Warning limits are our own simple screening rules.
- Promises vs Results and IPO Guide cover only a few companies, entered by hand.
- For learning only. This is not investment advice.

## Run it locally
```
pip install -r requirements.txt
streamlit run app.py
```

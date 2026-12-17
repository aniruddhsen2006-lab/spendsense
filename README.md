# SpendSense

**Know where every rupee goes.**
SpendSense turns bank and UPI SMS messages into clear spending insights, budget alerts and saving tips.

Built by Team Nexus Ninjas for HACKxCRAFT, E-Summit'26 (FinTech House).

## The problem
Students and first-time earners pay through UPI many times a day and lose track of their spending. The history sits inside hundreds of SMS messages, and manual expense apps get abandoned quickly.

## Features
- **SMS parser:** extracts amount, merchant and date from debit messages and ignores credits
- **Smart categories:** keyword rules first, with an optional AI fallback for unknown merchants
- **Dashboard:** category pie chart, daily spending bars and a transaction table
- **Budget tracker:** progress bar with a warning at 80% and an alert at 100%
- **AI saving tips and Q&A:** ask questions like "How much did I spend on food?"

## Tech stack
Python, Streamlit, pandas, Plotly, Claude API (optional)

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```

The app works fully with the built-in sample data. To turn on AI features, set an `ANTHROPIC_API_KEY` environment variable (or add it to Streamlit secrets).

## How it works
1. Paste or upload SMS messages
2. Regex extracts amount, merchant and date
3. Keywords (or AI) assign a category
4. The dashboard shows totals, charts and budget status

## Roadmap
- Auto-read SMS on Android
- Multi-bank and multi-account support
- Regional language support
- Savings goals and monthly reports

## Team
Aniruddh Sengupta, Kishan Singh

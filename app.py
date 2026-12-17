import os
import re
from datetime import datetime

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="SpendSense", page_icon="💸", layout="wide")

# ---------- Sample data ----------
SAMPLE_SMS = """Rs.250.00 debited from A/c XX1234 on 02-12-2026 to SWIGGY via UPI. Ref 1001
Rs.120.00 debited from A/c XX1234 on 02-12-2026 to UBER via UPI. Ref 1002
INR 599.00 paid to JIO RECHARGE on 03-12-2026 via UPI. Ref 1003
Rs.1,499.00 debited from A/c XX1234 on 03-12-2026 to AMAZON via UPI. Ref 1004
Rs.180.00 debited from A/c XX1234 on 04-12-2026 to ZOMATO via UPI. Ref 1005
Rs.60.00 debited from A/c XX1234 on 04-12-2026 to OLA via UPI. Ref 1006
Rs.349.00 debited from A/c XX1234 on 05-12-2026 to NETFLIX via UPI. Ref 1007
Rs.85.00 debited from A/c XX1234 on 05-12-2026 to CHAI POINT via UPI. Ref 1008
Rs.2,200.00 debited from A/c XX1234 on 06-12-2026 to MYNTRA via UPI. Ref 1009
Rs.310.00 debited from A/c XX1234 on 07-12-2026 to DOMINOS via UPI. Ref 1010
Rs.15,000.00 credited to A/c XX1234 on 07-12-2026 from PARENTS via UPI. Ref 1011
Rs.450.00 debited from A/c XX1234 on 08-12-2026 to RAPIDO via UPI. Ref 1012
Rs.799.00 debited from A/c XX1234 on 08-12-2026 to AIRTEL via UPI. Ref 1013
Rs.140.00 debited from A/c XX1234 on 09-12-2026 to BLINKIT via UPI. Ref 1014"""

CATEGORY_KEYWORDS = {
    "Food": ["swiggy", "zomato", "dominos", "chai", "cafe", "pizza", "blinkit", "zepto", "kfc", "mcdonald"],
    "Travel": ["uber", "ola", "rapido", "irctc", "redbus", "metro", "fuel", "petrol"],
    "Bills": ["jio", "airtel", "vi ", "electricity", "recharge", "broadband", "bsnl"],
    "Shopping": ["amazon", "flipkart", "myntra", "ajio", "meesho"],
    "Entertainment": ["netflix", "spotify", "hotstar", "prime", "bookmyshow"],
}
CATEGORIES = list(CATEGORY_KEYWORDS) + ["Other"]


# ---------- Parsing ----------
def parse_sms(sms: str):
    """Return a dict for debit messages, or None for credits/unparseable text."""
    text = sms.strip()
    if not text:
        return None
    lower = text.lower()
    if not any(w in lower for w in ["debited", "paid", "spent", "sent"]):
        return None

    amt = re.search(r"(?:Rs\.?|INR|₹)\s?([\d,]+(?:\.\d+)?)", text, re.I)
    if not amt:
        return None
    amount = float(amt.group(1).replace(",", ""))

    date_m = re.search(r"(\d{2}[-/]\d{2}[-/]\d{4})", text)
    date = datetime.today()
    if date_m:
        for fmt in ("%d-%m-%Y", "%d/%m/%Y"):
            try:
                date = datetime.strptime(date_m.group(1), fmt)
                break
            except ValueError:
                pass

    merchant_m = re.search(
        r"\b(?:to|at)\s+([A-Za-z0-9 &.\-]+?)(?=\s+(?:via|on|Ref|using)\b|\.|$)", text
    )
    merchant = merchant_m.group(1).strip() if merchant_m else "Unknown"

    return {"date": date, "merchant": merchant, "amount": amount, "raw": text}


def keyword_category(merchant: str):
    m = merchant.lower()
    for cat, words in CATEGORY_KEYWORDS.items():
        if any(w in m for w in words):
            return cat
    return None


# ---------- Optional AI (works without it) ----------
def get_ai_client():
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        try:
            key = st.secrets["ANTHROPIC_API_KEY"]
        except Exception:
            key = None
    if not key:
        return None
    try:
        import anthropic

        return anthropic.Anthropic(api_key=key)
    except Exception:
        return None


def ask_ai(client, prompt: str, max_tokens: int = 300) -> str:
    msg = client.messages.create(
        model="claude-sonnet-5-5",
        max_tokens=max_tokens,
        messages=[{"role": "user", "content": prompt}],
    )
    return msg.content[0].text.strip()


@st.cache_data(show_spinner=False)
def ai_category(merchant: str, _key_present: bool) -> str:
    client = get_ai_client()
    if not client:
        return "Other"
    try:
        out = ask_ai(
            client,
            f"Categorize the merchant '{merchant}' into exactly one of: "
            f"{', '.join(CATEGORIES)}. Reply with only the category name.",
            max_tokens=10,
        )
        return out if out in CATEGORIES else "Other"
    except Exception:
        return "Other"


def build_dataframe(sms_text: str) -> pd.DataFrame:
    rows = [r for r in (parse_sms(line) for line in sms_text.splitlines()) if r]
    df = pd.DataFrame(rows, columns=["date", "merchant", "amount", "raw"])
    if df.empty:
        return df
    key_present = get_ai_client() is not None
    cats = []
    for m in df["merchant"]:
        cats.append(keyword_category(m) or ai_category(m, key_present))
    df["category"] = cats
    return df


# ---------- Simple rule-based Q&A ----------
def answer_question(q: str, df: pd.DataFrame):
    ql = q.lower()
    for cat in CATEGORIES:
        if cat.lower() in ql:
            total = df.loc[df["category"] == cat, "amount"].sum()
            return f"You spent ₹{total:,.0f} on {cat}."
    if "total" in ql or "spent" in ql:
        return f"Your total spending is ₹{df['amount'].sum():,.0f}."
    if "most" in ql or "highest" in ql or "biggest" in ql:
        row = df.loc[df["amount"].idxmax()]
        return f"Your biggest expense was ₹{row['amount']:,.0f} at {row['merchant']} on {row['date']:%d %b}."
    return None


# ---------- UI ----------
st.title("💸 SpendSense")
st.caption("Turn bank & UPI SMS messages into clear spending insights.")

with st.sidebar:
    st.header("Your data")
    source = st.radio("Source", ["Use sample data", "Paste SMS", "Upload .txt/.csv"])
    sms_text = SAMPLE_SMS
    if source == "Paste SMS":
        sms_text = st.text_area("One SMS per line", height=200)
    elif source == "Upload .txt/.csv":
        f = st.file_uploader("File with one SMS per line", type=["txt", "csv"])
        sms_text = f.getvalue().decode("utf-8", errors="ignore") if f else ""
    budget = st.number_input("Monthly budget (₹)", min_value=0, value=8000, step=500)

df = build_dataframe(sms_text)

if df.empty:
    st.info("Add some SMS messages in the sidebar to get started.")
    st.stop()

total = df["amount"].sum()
c1, c2, c3 = st.columns(3)
c1.metric("Total spent", f"₹{total:,.0f}")
c2.metric("Transactions", len(df))
c3.metric("Top category", df.groupby("category")["amount"].sum().idxmax())

# Budget alert
if budget > 0:
    pct = total / budget
    st.progress(min(pct, 1.0), text=f"{pct:.0%} of budget used")
    if pct >= 1:
        st.error("🚨 You've crossed your budget!")
    elif pct >= 0.8:
        st.warning("⚠️ You've used over 80% of your budget.")
    else:
        st.success("✅ You're within budget.")

left, right = st.columns(2)
with left:
    by_cat = df.groupby("category", as_index=False)["amount"].sum()
    st.plotly_chart(px.pie(by_cat, names="category", values="amount", title="Spending by category"),
                    use_container_width=True)
with right:
    daily = df.groupby(df["date"].dt.date, as_index=False)["amount"].sum()
    st.plotly_chart(px.bar(daily, x="date", y="amount", title="Daily spending"),
                    use_container_width=True)

st.subheader("Transactions")
st.dataframe(df[["date", "merchant", "category", "amount"]].sort_values("date", ascending=False),
             use_container_width=True, hide_index=True)

# AI insights
st.subheader("💡 Insights")
client = get_ai_client()
summary = by_cat.to_dict("records")
if st.button("Get saving tips"):
    if client:
        with st.spinner("Thinking..."):
            try:
                st.write(ask_ai(client, f"Spending by category (INR): {summary}. Budget: {budget}. "
                                        "Give 3 short, practical saving tips for a college student."))
            except Exception as e:
                st.error(f"AI request failed: {e}")
    else:
        top = by_cat.sort_values("amount", ascending=False).iloc[0]
        st.write(f"- Your biggest spend is **{top['category']}** (₹{top['amount']:,.0f}). Try cutting it by 15%.\n"
                 "- Set a weekly limit instead of a monthly one.\n"
                 "- Review subscriptions you rarely use.\n\n"
                 "_Add an ANTHROPIC_API_KEY for personalized AI tips._")

st.subheader("💬 Ask about your spending")
q = st.text_input("e.g. How much did I spend on food?")
if q:
    ans = answer_question(q, df)
    if ans:
        st.write(ans)
    elif client:
        try:
            st.write(ask_ai(client, f"Transactions: {df[['date','merchant','category','amount']].astype(str).to_dict('records')}\n"
                                    f"Question: {q}\nAnswer briefly."))
        except Exception as e:
            st.error(f"AI request failed: {e}")
    else:
        st.write("Try asking about a category (food, travel, bills...), your total, or your biggest expense.")

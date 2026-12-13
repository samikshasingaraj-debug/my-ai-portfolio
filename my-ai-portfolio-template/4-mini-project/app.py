import os
import json
import re
from typing import List, Dict, Any

import pandas as pd
import streamlit as st
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

CATEGORIES = ["Food", "Rent", "Shopping", "Salary", "Transfer", "EMI", "Other"]
REQUIRED_COLUMNS = ["txn_date", "narration", "debit", "credit", "balance"]

st.set_page_config(page_title="Bank Transaction Categorizer", page_icon="💳", layout="wide")
st.title("💳 Bank Transaction Categorizer")
st.caption("Upload a synthetic bank-statement CSV to categorize transactions and understand monthly cash flow.")

def clean_account_numbers(text: str) -> str:
    """Mask long digit sequences before narration is sent to the AI service."""
    return re.sub(r"\b\d{6,}\b", "[MASKED]", str(text))

def extract_json(text: str):
    """Parse a JSON array, allowing harmless Markdown code fences."""
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.I)
    text = re.sub(r"\s*```$", "", text)
    start, end = text.find("["), text.rfind("]")
    if start == -1 or end == -1:
        raise ValueError("AI response did not contain a JSON array.")
    return json.loads(text[start:end + 1])

def categorize_batch(client: Groq, batch: pd.DataFrame, model: str) -> List[Dict[str, Any]]:
    items = []
    for idx, row in batch.iterrows():
        items.append({
            "txn_index": int(idx),
            "narration": clean_account_numbers(row["narration"]),
            "debit": None if pd.isna(row["debit"]) else float(row["debit"]),
            "credit": None if pd.isna(row["credit"]) else float(row["credit"]),
        })

    prompt = f"""
You categorize bank transaction descriptions.
Allowed categories: {", ".join(CATEGORIES)}.
Return a valid JSON object with this exact structure:
{{"transactions":[{{"txn_index":0,"category":"Food","confidence":0.95}}]}}
The transactions value must contain one object for every supplied transaction.
Each object must contain txn_index (integer), category (one allowed category),
confidence (number from 0 to 1). Do not invent indexes or transactions.
Use narration and debit/credit context. Salary is income from an employer.
Transfer is a person-to-person or account transfer. Unclear refunds/credits should be Other.
Transactions:
{json.dumps(items, ensure_ascii=False)}
"""
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "You are a careful bank transaction categorization assistant. Follow the JSON output format exactly."},
            {"role": "user", "content": prompt},
        ],
        temperature=0,
        response_format={"type": "json_object"},
    )
    content = response.choices[0].message.content or ""
    # Some models return an object wrapper; normalize it to an array.
    parsed = json.loads(content)
    if isinstance(parsed, dict):
        if "transactions" in parsed:
            parsed = parsed["transactions"]
        elif "results" in parsed:
            parsed = parsed["results"]
        else:
            raise ValueError("AI JSON object must contain 'transactions' or 'results'.")
    if not isinstance(parsed, list):
        raise ValueError("AI response must be a JSON array.")
    return parsed

def validate_and_prepare(uploaded_file):
    df = pd.read_csv(uploaded_file)
    if df.empty:
        raise ValueError("The uploaded CSV is empty.")
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError("Missing required columns: " + ", ".join(missing))
    df = df[REQUIRED_COLUMNS].copy()
    df["txn_date"] = pd.to_datetime(df["txn_date"], errors="coerce")
    if df["txn_date"].isna().any():
        raise ValueError("Some txn_date values are missing or invalid.")
    df["narration"] = df["narration"].fillna("").astype(str)
    if (df["narration"].str.strip() == "").any():
        raise ValueError("Narration cannot be blank.")
    for col in ["debit", "credit", "balance"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    if df["balance"].isna().any():
        raise ValueError("Balance must contain a valid number in every row.")
    both = df["debit"].notna() & df["credit"].notna()
    neither = df["debit"].isna() & df["credit"].isna()
    if both.any() or neither.any():
        raise ValueError("Each row must have either debit or credit, but not both.")
    if (df[["debit", "credit"]].fillna(0) < 0).any().any():
        raise ValueError("Debit and credit amounts cannot be negative.")
    df.insert(0, "txn_index", range(len(df)))
    return df

with st.sidebar:
    st.header("Settings")
    threshold = st.slider("Confidence threshold", min_value=0.0, max_value=1.0, value=0.70, step=0.05)
    batch_size = st.selectbox("Transactions per AI batch", [10, 20, 25, 40], index=1)
    model = st.text_input("Groq model", value="openai/gpt-oss-120b")
    st.caption("Keep your API key in Streamlit Secrets or a local .env file. Never paste it into this code.")

uploaded = st.file_uploader("Upload bank_transactions.csv", type=["csv"])
if uploaded:
    try:
        df = validate_and_prepare(uploaded)
        st.success(f"Loaded and validated {len(df)} transactions.")
        with st.expander("Preview uploaded data", expanded=True):
            st.dataframe(df.drop(columns=["txn_index"]), use_container_width=True)

        api_key = None
        try:
            api_key = st.secrets.get("GROQ_API_KEY")
        except Exception:
            api_key = None
        if not api_key:
            api_key = os.getenv("GROQ_API_KEY")

        if not api_key:
            st.warning("Groq API key not found. Add GROQ_API_KEY to .env (local) or Streamlit Secrets (deployment), then rerun.")
        else:
            if st.button("✨ Categorize transactions with AI", type="primary"):
                client = Groq(api_key=api_key)
                results = []
                progress = st.progress(0)
                status = st.empty()
                batches = [df.iloc[i:i + batch_size] for i in range(0, len(df), batch_size)]
                try:
                    for batch_no, batch in enumerate(batches, start=1):
                        status.write(f"Categorizing batch {batch_no} of {len(batches)}...")
                        batch_results = categorize_batch(client, batch, model)
                        expected = set(batch["txn_index"].astype(int).tolist())
                        seen = set()
                        for item in batch_results:
                            idx = int(item["txn_index"])
                            category = str(item["category"]).strip()
                            confidence = float(item["confidence"])
                            if idx not in expected or idx in seen:
                                raise ValueError("AI returned an unexpected or duplicate transaction index.")
                            if category not in CATEGORIES:
                                raise ValueError(f"AI returned an invalid category: {category}")
                            if not 0 <= confidence <= 1:
                                raise ValueError("AI confidence must be between 0 and 1.")
                            seen.add(idx)
                            results.append({"txn_index": idx, "category": category, "confidence": confidence})
                        if seen != expected:
                            raise ValueError("AI did not return a result for every transaction in the batch.")
                        progress.progress(batch_no / len(batches))

                    result_df = pd.DataFrame(results)
                    out = df.merge(result_df, on="txn_index", how="left", validate="one_to_one")
                    out["review_status"] = out["confidence"].apply(
                        lambda x: "Needs review" if pd.isna(x) or x < threshold else "Auto-categorized"
                    )
                    st.session_state["categorized"] = out
                    status.success("Categorization completed.")
                except Exception as e:
                    st.error(f"Could not complete AI categorization: {e}")
                    st.info("Check your API key, model name, internet connection and AI response. You can try again.")

        if "categorized" in st.session_state:
            out = st.session_state["categorized"].copy()
            st.subheader("Categorized transactions")
            review_count = int((out["review_status"] == "Needs review").sum())
            st.metric("Transactions held for review", review_count)
            st.caption("Rows below the confidence threshold are excluded from automatic totals.")
            st.dataframe(
                out.style.apply(
                    lambda row: ["background-color: #fff0cc" if row["review_status"] == "Needs review" else "" for _ in row],
                    axis=1
                ),
                use_container_width=True
            )

            eligible = out[out["review_status"] == "Auto-categorized"].copy()
            eligible["month"] = eligible["txn_date"].dt.to_period("M").astype(str)
            eligible["income"] = eligible["credit"].fillna(0)
            eligible["spending"] = eligible["debit"].fillna(0)
            eligible["net_savings"] = eligible["income"] - eligible["spending"]

            st.subheader("Monthly financial summary (high-confidence rows only)")
            if eligible.empty:
                st.warning("No transactions meet the confidence threshold. Automatic totals are therefore zero.")
            else:
                monthly = eligible.groupby("month", as_index=False).agg(
                    income=("income", "sum"),
                    spending=("spending", "sum"),
                    savings=("net_savings", "sum")
                )
                st.dataframe(monthly.style.format({"income": "₹{:,.2f}", "spending": "₹{:,.2f}", "savings": "₹{:,.2f}"}), use_container_width=True)
                c1, c2, c3 = st.columns(3)
                c1.metric("Total income", f"₹{eligible['income'].sum():,.2f}")
                c2.metric("Total spending", f"₹{eligible['spending'].sum():,.2f}")
                c3.metric("Net savings", f"₹{eligible['net_savings'].sum():,.2f}")

                st.subheader("Monthly spending by category")
                spending_by_category = eligible[eligible["debit"].notna()].groupby("category")["debit"].sum().sort_values(ascending=False)
                if not spending_by_category.empty:
                    st.bar_chart(spending_by_category)
                else:
                    st.info("No debit transactions are available for the chart.")

                st.subheader("AI spending insight")
                # Insight is computed from pandas totals; no full statement is sent to the LLM.
                highest = spending_by_category.index[0] if not spending_by_category.empty else "none"
                highest_amt = float(spending_by_category.iloc[0]) if not spending_by_category.empty else 0.0
                summary_payload = {
                    "months": monthly.to_dict(orient="records"),
                    "highest_spending_category": highest,
                    "highest_spending_amount": round(highest_amt, 2),
                    "high_confidence_transaction_count": int(len(eligible)),
                }
                try:
                    insight_response = client.chat.completions.create(
                        model=model,
                        messages=[
                            {"role": "system", "content": "Explain monthly spending summaries in plain, cautious language. Use only the supplied aggregate figures. Do not invent advice or facts."},
                            {"role": "user", "content": "Write a short monthly spending insight using only these Pandas-computed aggregate figures.\n" + json.dumps(summary_payload)}
                        ],
                        temperature=0.2,
                    )
                    insight = insight_response.choices[0].message.content or "No insight was returned."
                    st.info(insight)
                except Exception:
                    st.warning("The AI insight could not be generated. The Pandas-computed monthly summary above is still available.")

            download = out.drop(columns=["txn_index"]).to_csv(index=False).encode("utf-8")
            st.download_button("⬇️ Download categorized CSV", data=download, file_name="categorized_transactions.csv", mime="text/csv")
    except Exception as e:
        st.error(f"Invalid CSV: {e}")
else:
    st.info("Start by uploading the sample CSV from the project's data folder.")

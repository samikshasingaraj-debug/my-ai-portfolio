# AI-19: Bank Transaction Categorizer

A Streamlit mini-project that validates a bank-statement-style CSV, categorizes transaction narrations through the Groq API, calculates monthly totals with Pandas, flags low-confidence rows, and offers a categorized CSV download.

## Project structure

```text
AI19_Bank_Transaction_Categorizer/
├── app.py
├── requirements.txt
├── .env.example
├── README.md
├── test-log.md
├── data/
│   └── bank_transactions.csv
└── prompts/
    └── category_prompt.txt
```

## 1. Requirements

- Python 3.10 or newer
- A Groq API key
- Internet connection for the Groq API

## 2. Run locally

Open a terminal in this project folder and run:

```bash
python -m venv .venv
```

Activate the environment:

**Windows**
```bash
.venv\Scripts\activate
```

**macOS/Linux**
```bash
source .venv/bin/activate
```

Install packages:

```bash
pip install -r requirements.txt
```

Create a `.env` file by copying `.env.example`, then replace the placeholder with your own Groq API key. Do not commit `.env` to GitHub.

Run the app:

```bash
streamlit run app.py
```

Upload `data/bank_transactions.csv` in the app.

## 3. Groq API key

Create an API key in the Groq developer console. For local use, place it in `.env` as `GROQ_API_KEY=...`. For Streamlit Community Cloud, add `GROQ_API_KEY` in the app's Secrets settings. Never hardcode or commit the key.

The model name can be changed in the app's sidebar if the default model is unavailable on your Groq account.

## 4. AI workflow

1. Pandas reads and validates the CSV.
2. Required columns and debit/credit row rules are checked.
3. Narration reference-number sequences are masked before sending to Groq.
4. Only the narration, debit, credit and transaction index needed for categorization are sent in batches.
5. The app validates the returned JSON, category, confidence and transaction indexes.
6. Rows below the user-selected confidence threshold receive `Needs review`.
7. Only rows marked `Auto-categorized` are included in automatic monthly totals.
8. Pandas calculates income, spending, savings and category totals.

## 5. Responsible AI and limitations

- Use synthetic statements only. Do not upload real personal or confidential bank data.
- Account-like digit sequences in narration are masked before AI processing.
- AI categories and confidence scores can be wrong. Review low-confidence rows manually.
- The spending insight is generated from Pandas-computed figures, not guessed by the LLM.
- The app reports API and invalid-output errors in the interface.

## 6. Dataset

`data/bank_transactions.csv` is a synthetic dataset with 150 rows. It contains the required columns: `txn_date`, `narration`, `debit`, `credit`, and `balance`.

## 7. Testing

Record at least 10 test inputs and outcomes in `test-log.md`. Include a narration containing only a reference number and a refund credit. Make one prompt change, repeat relevant tests, and honestly report whether it improved results.

## 8. Deployment

1. Push this project to a GitHub repository.
2. Create a Streamlit Community Cloud app connected to the repository.
3. Set the main file path to `app.py`.
4. Add `GROQ_API_KEY` in the app's Secrets settings.
5. Deploy and test using the sample CSV.
6. Add the live application URL here: **[Add deployed app URL]**.

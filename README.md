# Zippto Night Owl | Profitability & Growth Analytics

**Decision:** Target a lean city-specific pilot rather than expanding midnight delivery or continuing the universal free-delivery subsidy. Night operations lost INR 6.32 lakh in eight weeks, despite strong repeat rates and initially increased demand.

## Reproduce locally (Windows / VS Code)

1. Put the original nine assessment files in `data/raw/` (not checked in).
2. In the project root, create and activate a Python environment:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   python run_all.py
   python -m pytest -q
   python -m streamlit run app.py
   ```
3. The full pipeline creates private delivered-order extracts under `data/processed/`, public aggregate CSVs under `data/dashboard/`, and report/answer files in `reports/`. The dashboard needs only those aggregates and report CSVs, not the private data.

## Deliverables
- [Business report](reports/final_report.pdf) and [one-page CFO memo](reports/cfo_memo.pdf)
- [12 answers and SQL](reports/zippto_answer_table.csv) and [SQL source](sql/zippto_12_questions.sql)
- [Data-quality audit](reports/data_quality_audit.csv)
- [City and band economics](reports/city_band_economics.csv)
- [Experiment results](reports/experiment_results.csv), [randomization](reports/randomization_checks.csv), [weekly readout](reports/experiment_weekly.csv)
- [AI judgment](reports/ai_usage_log.md)
- Source: `src/analysis.py`, numbered wrappers, `run_all.py`, `app.py`; checks in `tests/`.

## Methods and boundaries
Night is 00:00–03:59:59 IST; launch cutoff: 28 Sep 2026. Data ends 22 Nov 2026. Refund amounts are linked to original delivered orders. Net GMV subtracts refunds; the supplied cost formula defines net revenue as 22% of (gross GMV minus discount) plus delivery fee. A refund-adjusted profitability sensitivity is separate from this specified formula. Store costs apply to every eligible store-day even when no orders; for order-level dashboard segments, occupied store-night fixed cost is allocated equally per delivered order. There were zero empty store-nights in this dataset. Experimental allocated costs are a descriptive accounting allocation; variable margin/user is the clearer incremental causal metric. Confidence intervals are unadjusted exploratory comparisons.

## Publish
After confirming competition data-sharing terms permit public aggregate outputs, commit code, report PDFs and data/dashboard CSVs to the new public GitHub repository. Leave raw orders and private cleaned extracts ignored. Deploy `app.py` from the repo using Streamlit Community Cloud, then test the app and PDF URLs in a signed-out/incognito browser. Do not claim a live deployment until verified.

If using this as an assessment, disclose AI assistance honestly and understand the code. There is no fabricated commit history. Public URLs must be created and verified by the submitter.
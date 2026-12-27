# Submit the project (Windows)

1. Extract this archive into a temporary folder. Copy its contents into your **existing** cloned zippto-night-owl-analytics repository. Merge matching folders; allow replacing starter scripts, README, requirements and .gitignore. Keep the original .git folder and data/raw folder untouched.
2. Open the root folder in VS Code. In the existing (.venv) terminal:
   - `python -m pip install -r requirements.txt`
   - `python run_all.py`
   - `python -m pytest -q`
   - `python -m streamlit run app.py`
3. Test the dashboard with All/All/All/All; then Night and city/week/group filters. Confirm Night shows 29,343 orders, INR -21.52 margin/order, 85.72% repeat and 80.31% on-time. The day margin is INR 97.17/order.
4. Open reports/final_report.pdf, inspect the nine pages, and review reports/ai_usage_log.md. The report includes the one-page CFO memo and all queries.
5. Stop Streamlit using Ctrl+C. Before pushing, run `git status --short` and `git ls-files data/raw data/processed`. The second command should print nothing; never publish raw data unless authorized. If files were tracked earlier, remove them from the Git index without deleting local files and verify the status; removing files in a new commit does not erase earlier public history.
6. Once the permitted aggregate sharing is confirmed, run:
   - `git add .`
   - `git status`
   - `git commit -m "Complete Zippto analytics and experiment dashboard"`
   - `git push origin main`
7. Open the public GitHub repository in an incognito window. Deploy Streamlit Community Cloud from the public repository, branch main, entrypoint app.py. Test the assigned URL signed out. The deployment reads the aggregate tables already in git and does not need raw data.
8. Copy the repository URL, deployed app URL and GitHub URL of reports/final_report.pdf to the submission form. Verify each URL while signed out. Do not submit placeholders.

## Walkthrough preparation

- Why use order_id deduplication rather than exact row deduplication? Copies can have city aliases and different timestamp formats; after canonicalizing, all substantive fields agree.
- Why convert UTC before assigning time band? 17,710 raw records change night/day labels; 00:00 to before 04:00 refers to IST.
- Why link refund records? A negative refund is a financial adjustment, not another delivered order. Use parent ID by removing -R.
- Cost build: 22% of (GMV minus discount) plus fee, minus hourly rider cost, INR 7 packaging and INR 2,300 per eligible store-night. 16 stores x 56 nights = INR 2,060,800.
- Why are free-delivery users included even when they never ordered? Assignment-level intent-to-treat avoids biased denominator. Frequency increase +14.85%; conversion/AOV not clearly different. Incremental variable margin/user fell INR 12.48.
- Could experiment be wrong? Balance checks do not prove randomization; metrics use user-level tests and cluster-aware ratios, novelty fades, only eight weeks observed, shared fixed-cost allocation not causal.
- AI mistake: whitespace was omitted in the first city normalization and store master checks detected 20,665 missed raw rows. Corrected by stripping whitespace and validating.

## Submission description

Evaluated Zippto's midnight grocery delivery profitability and customer adoption using Python, SQL, randomized experiment analysis and an interactive Streamlit dashboard. Identified INR 6.32 lakh contribution loss despite 85.72% night repeat and 14.85% frequency lift from free delivery. Recommended a lean, city-specific pilot and targeted incentive experiments.

Only claim deployment and personal verification after you actually complete them. Do not fabricate commit history.
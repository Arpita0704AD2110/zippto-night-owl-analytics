# AI assistance and validation

AI helped propose the data model, generate candidate Python/SQL queries, design the dashboard, choose a user-level experiment analysis and draft a report. It was not treated as an answer key.

## Concrete mistake and correction
An early city normalization attempt mapped lowercase names without stripping surrounding whitespace. This counted 81,694 corrections instead of the correct 102,359 (20,665 missed records). Comparing the mapped city to store master data exposed the mismatch: 'bengaluru ' and 'hyderabad ' had trailing spaces. The final pipeline trims whitespace, normalizes case and aliases, then asserts that every mapped city agrees with the store dimension.

## Independent checks performed
- Reconciled raw rows against unique IDs, test, refund, cancelled and delivered rows.
- Validated duplicate business fields after timezone and city normalization.
- Cross-checked all 12 SQL outputs with an independent Pandas calculation on the supplied dataset.
- Checked all refund IDs link to delivered parent IDs, and the calendar covers all 896 eligible store-nights.
- Tested that dashboard totals match SQL Q6, Q8 and Q12 denominators.
- Used assignment-level comparisons (not independent orders) for experiment significance.

The above describes assistance and verification performed in the analysis environment. Reviewer/submitter should run the scripts locally, personally verify the outputs, and record any additional observations rather than claiming checks not actually completed.
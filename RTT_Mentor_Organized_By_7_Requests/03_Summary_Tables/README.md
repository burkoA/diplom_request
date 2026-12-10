# 3. CSV summaries and code for Tables 6 and 7

**Request #3:** exact statistics, program.

- `summarize.py`: source code calculating all statistics from `02_Normalized_Data/`.
- `group_summary.csv`: 15 city × network × cloud groups.
- `per_run.csv`: 144 individual runs with detailed statistics, full precision.
- `table6_warsaw.csv` and `table7_ivano_frankivsk.csv`: created summary table for each town.

**Computations:** mean and median on pooled unique successful RTT values per city/network. P95/P99 via `numpy.percentile(..., method='linear')`, not an average of per-run percentiles. Loss % = 100 × (sent − unique received)/sent. Duplicate responses are counted separately and excluded from RTT percentiles.

To regenerate: `py .\RTT_Mentor_Organized_By_7_Requests\03_Summary_Tables\summarize.py` (after the parser).

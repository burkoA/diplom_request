# Summary tables and statistical analysis

- `summarize.py`: reproduces the original packet-descriptive Tables 6 and 7.
- `per_run.csv`: original per-run statistics (144 runs).
- `group_summary.csv`: pooled descriptive statistics for 15 conditions.
- `table6_warsaw.csv` and `table7_ivano_frankivsk.csv`: original published
  values, **not** inferential tests over independent packets.
- `run_level_analysis.py`: new run-unit statistical analysis of existing logs.
- `run_level_diagnostics.csv`: one record per run with jitter proxy, packet
  loss, delay/loss bursts, first-packet effect, lag-1 RTT correlation.
- `run_level_bootstrap_summary.csv`: mean of run-level metrics and 95% CIs
  based on resampling entire runs.
- `run_level_diagnostic_summary.csv`: per-configuration description of RTT-change proxy, loss bursts, and delay bursts (>100 ms), generated from whole runs.
- `METHODS_RUN_LEVEL.md`: formulas, assumptions, and limitations.

Generate everything with `07_Full_Pipeline/run_all.sh` or `run_all.cmd`.

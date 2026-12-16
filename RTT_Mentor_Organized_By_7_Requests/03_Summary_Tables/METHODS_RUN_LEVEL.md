# Run-level supplementary analysis

## Purpose

The published Tables 6 and 7 describe pooled successful packet RTTs. These
numbers are not replaced here. Within each 100-probe run, consecutive pings
can be autocorrelated; therefore individual packets are **not** independent
units for statistical inference. Each complete ping run is the resampling unit.

## Data, estimands, and confidence intervals

The script reads `02_Normalized_Data/per_packet.csv` and `run_metadata.csv`
and creates `run_level_diagnostics.csv` (144 runs) and
`run_level_bootstrap_summary.csv` (15 city/network/provider conditions).

Within each run it computes mean, median, P95, P99, loss rate, and the mean
absolute RTT change between replies with **adjacent sequence numbers**.
The latter is an RTT-variation measure, not one-way IP packet-delay variation.

For each condition, the script reports the arithmetic mean of the per-run
means, per-run medians and per-run P95s. These **run-level estimands differ
from percentiles calculated over all pooled packets** and should not be mixed
up with the original Table 6/7 entries.

95% percentile bootstrap intervals are computed by sampling the whole runs
with replacement (10,000 resamples, fixed RNG seed 20261211). All replies
belonging to a selected run are implicitly treated as one cluster.
The intervals quantify between-run variation **conditional on the available
runs being representative and sufficiently independent**. With only 12 or 6
runs per condition, these assumptions are weak and the intervals can be
unstable; they must not be interpreted as definitive provider rankings.

## Exploratory diagnostics

- Loss bursts are runs of adjacent missing ICMP sequence numbers.
- Delay bursts are runs of adjacent sequence numbers whose RTT exceeds
  **100 ms**. This is a declared descriptive threshold, not a universal gaming
  QoE threshold. Missing responses interrupt delay bursts.
- A first-packet effect is the RTT of the first **sent** sequence number
  minus the median RTT of the other successfully received replies in that run.
  The value is absent if the first request had no reply.
- Lag-one RTT correlation is calculated from available reply pairs with
  consecutive sequence numbers. This is an exploratory within-run diagnostic;
  it is not a robust estimate of the long-run autocorrelation structure.
- ECDF and CCDF graphics plot pooled packet RTT distributions as **descriptive**
  curves; no confidence intervals are based on treating these packets as
  independent.

Sequence conventions (starts at 0 or 1) are inferred from the original
trace's file-level series. No new measurement was performed.

## Reproduction

Run from the project root (after `parse_logs.py`):

```bash
python3 03_Summary_Tables/run_level_analysis.py
python3 04_Figures/plot_distributions.py
```

The full `07_Full_Pipeline/run_all.sh` and `run_all.cmd` also execute these steps.

## Diagnostic group summary

`run_level_diagnostic_summary.csv` is created from the run-level records by
`run_level_analysis.py`. It reports mean and median within-run RTT-variation
proxies, counts of contiguous missing-response bursts, and counts of contiguous
received RTT bursts exceeding the stated descriptive threshold of 100 ms.

In the current raw data there are 10 distinct loss bursts and 408 high-RTT
bursts across 144 runs. The maximum burst comprises 5 missing probes,
while the maximum high-RTT burst comprises 32 received probes. These are
event counts within runs, not independent samples for inference.

The repository intentionally does not infer unavailable wall-clock timestamps,
randomized session assignments, or paired cloud-provider sessions.

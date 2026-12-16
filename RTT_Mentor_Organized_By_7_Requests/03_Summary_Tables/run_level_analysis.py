#!/usr/bin/env python3
from __future__ import annotations
import csv
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
NORMALIZED = ROOT / "02_Normalized_Data"
OUTPUT = ROOT / "03_Summary_Tables"
OUTPUT.mkdir(parents=True, exist_ok=True)
BOOTSTRAP_ITERATIONS = 10000
BOOTSTRAP_SEED = 20261211
DELAY_THRESHOLD_MS = 100.0


def load_csv(path):
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def save_csv(path, rows):
    if not rows:
        raise ValueError(f"No results for {path.name}")
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def run_lengths(sequence, matches):
    lengths = []
    length = 0
    for flag in matches:
        if flag:
            length += 1
        elif length:
            lengths.append(length)
            length = 0
    if length:
        lengths.append(length)
    return lengths


def paired_lag_one(seq_rtt):
    pairs = [(seq_rtt[j][1], seq_rtt[j+1][1])
             for j in range(len(seq_rtt)-1)
             if seq_rtt[j+1][0] == seq_rtt[j][0]+1]
    if len(pairs) < 4:
        return float("nan")
    x, y = np.array(pairs, dtype=float).T
    if float(np.std(x)) == 0 or float(np.std(y)) == 0:
        return float("nan")
    return float(np.corrcoef(x, y)[0, 1])


def grouped_ci(values, rng):
    values = np.asarray(values, dtype=float)
    mean = float(np.mean(values))
    indices = rng.integers(0, len(values), size=(BOOTSTRAP_ITERATIONS, len(values)))
    replicated = np.mean(values[indices], axis=1)
    lo, hi = np.percentile(replicated, [2.5, 97.5], method="linear")
    return mean, float(lo), float(hi)


def main():
    runs = load_csv(NORMALIZED / "run_metadata.csv")
    packets = load_csv(NORMALIZED / "per_packet.csv")
    by_run = defaultdict(list)
    for pkt in packets:
        by_run[pkt["run_id"]].append((int(pkt["seq"]), float(pkt["rtt_ms"])))
    file_start = {}
    for run in runs:
        seqs = [x for x, _ in by_run[run["run_id"]]]
        if 0 in seqs:
            file_start[run["file"]] = 0
        elif 100 in seqs:
            file_start.setdefault(run["file"], 1)
    for run in runs:
        if run["file"] not in file_start:
            raise ValueError(f"Cannot determine ICMP sequence base: {run['file']}")

    details = []
    grouped = defaultdict(list)
    for run in runs:
        seq_rtt = sorted(by_run[run["run_id"]])
        seq_to_rtt = dict(seq_rtt)
        sent = int(run["sent"])
        begin = file_start[run["file"]]
        expected = list(range(begin, begin + sent))
        if any(seq not in expected for seq in seq_to_rtt):
            raise ValueError(f"Unexpected sequence number in {run['run_id']}")
        missing = [seq not in seq_to_rtt for seq in expected]
        assert sum(missing) == int(run["lost"]), run["run_id"]
        missing_bursts = run_lengths(expected, missing)
        delay_flags = [(seq in seq_to_rtt and seq_to_rtt[seq] > DELAY_THRESHOLD_MS)
                       for seq in expected]
        delay_bursts = run_lengths(expected, delay_flags)
        values = np.array([v for _, v in seq_rtt], dtype=float)
        consecutive_changes = np.array([abs(seq_rtt[i+1][1]-seq_rtt[i][1])
            for i in range(len(seq_rtt)-1) if seq_rtt[i+1][0] == seq_rtt[i][0]+1],dtype=float)
        first = seq_to_rtt.get(begin)
        remaining = np.array([v for seq, v in seq_rtt if seq != begin], dtype=float)
        first_effect = float(first-np.median(remaining)) if first is not None and len(remaining) else float('nan')
        row = dict(run_id=run["run_id"],location=run["location"],network=run["network"],
            provider=run["provider"],n_sent=sent,n_received=len(values),
            mean_rtt_ms=float(np.mean(values)),median_rtt_ms=float(np.median(values)),
            p95_rtt_ms=float(np.percentile(values,95)),p99_rtt_ms=float(np.percentile(values,99)),
            loss_percent=100.0 * int(run["lost"])/sent,
            jitter_abs_adjacent_rtt_ms=float(np.mean(consecutive_changes)) if len(consecutive_changes) else float('nan'),
            lag1_rtt_acf=paired_lag_one(seq_rtt),
            first_packet_rtt_ms=first if first is not None else '',
            first_minus_rest_median_ms=first_effect if np.isfinite(first_effect) else '',
            above_100ms_percent=100.0 * float(np.mean(values>DELAY_THRESHOLD_MS)),
            delay_bursts_100ms=len(delay_bursts),longest_delay_burst=len(delay_bursts) and max(delay_bursts) or 0,
            loss_bursts=len(missing_bursts),longest_loss_burst=len(missing_bursts) and max(missing_bursts) or 0)
        details.append(row)
        grouped[(run["location"],run["network"],run["provider"])].append(row)
    save_csv(OUTPUT / "run_level_diagnostics.csv", details)

    rng = np.random.default_rng(BOOTSTRAP_SEED)
    summaries = []
    for (city, network, provider), items in sorted(grouped.items()):
        row = dict(location=city,network=network,provider=provider,runs=len(items),
            bootstrap_resamples=BOOTSTRAP_ITERATIONS)
        for metric, prefix in [("mean_rtt_ms","mean_of_run_means"),
                               ("median_rtt_ms","mean_of_run_medians"),
                               ("p95_rtt_ms","mean_of_run_p95s"),
                               ("loss_percent","mean_run_loss_pct"),
                               ("jitter_abs_adjacent_rtt_ms","mean_run_jitter_ms")]:
            vals = [float(item[metric]) for item in items if item[metric] != '' and np.isfinite(float(item[metric]))]
            if len(vals) != len(items):
                raise ValueError(f"Incomplete metric {metric} in group {(city,network,provider)}")
            mid, low, high = grouped_ci(vals,rng)
            row[prefix] = mid
            row[prefix+"_ci_low"] = low
            row[prefix+"_ci_high"] = high
        row["first_packet_n"] = sum(item["first_minus_rest_median_ms"] != '' for item in items)
        if row["first_packet_n"]:
            vals = [float(item["first_minus_rest_median_ms"]) for item in items if item["first_minus_rest_median_ms"] != '']
            row["first_packet_effect_mean_ms"] = float(np.mean(vals))
        else:
            row["first_packet_effect_mean_ms"] = ''
        acf = [float(item["lag1_rtt_acf"]) for item in items if np.isfinite(float(item["lag1_rtt_acf"]))]
        row["lag1_acf_median"] = float(np.median(acf)) if acf else ''
        row["total_loss_bursts"] = sum(item["loss_bursts"] for item in items)
        row["total_delay_bursts_100ms"] = sum(item["delay_bursts_100ms"] for item in items)
        row["max_delay_burst_len"] = max(item["longest_delay_burst"] for item in items)
        summaries.append(row)
    save_csv(OUTPUT / "run_level_bootstrap_summary.csv", summaries)
    diag_summary = []
    for (city, network, provider), items in sorted(grouped.items()):
        jitter = [float(item["jitter_abs_adjacent_rtt_ms"]) for item in items]
        diag_summary.append(dict(
            location=city, network=network, provider=provider,
            runs=len(items),
            mean_run_jitter_proxy_ms=float(np.mean(jitter)),
            median_run_jitter_proxy_ms=float(np.median(jitter)),
            loss_bursts=sum(int(item["loss_bursts"]) for item in items),
            maximum_loss_burst_packets=max(int(item["longest_loss_burst"]) for item in items),
            delay_bursts_over_100ms=sum(int(item["delay_bursts_100ms"]) for item in items),
            maximum_delay_burst_packets=max(int(item["longest_delay_burst"]) for item in items)))
    save_csv(OUTPUT / "run_level_diagnostic_summary.csv", diag_summary)
    print(f"Computed {len(details)} run-level records and {len(summaries)} groups; "
          f"{BOOTSTRAP_ITERATIONS} whole-run bootstrap resamples per statistic.")

if __name__ == "__main__":
    main()

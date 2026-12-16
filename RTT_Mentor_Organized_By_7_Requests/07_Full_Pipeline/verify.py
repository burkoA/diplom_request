#!/usr/bin/env python3
from __future__ import annotations

from collections import Counter, defaultdict
import csv
import hashlib
import math
from pathlib import Path
import statistics
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "01_Raw_Data"
PACKET_CSV = "02_Normalized_Data/per_packet.csv"
EVENT_CSV = "02_Normalized_Data/per_event.csv"
RUN_CSV = "02_Normalized_Data/run_metadata.csv"
GROUP_CSV = "03_Summary_Tables/group_summary.csv"
RUN_STATS_CSV = "03_Summary_Tables/per_run.csv"
PROVIDERS = ("AWS", "Azure", "GCP")
NETWORKS = ("Wi-Fi", "4G", "5G")


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def read_csv(relative_path: str) -> list[dict[str, str]]:
    path = ROOT / relative_path
    require(path.is_file(), f"Missing {relative_path}; run the preceding pipeline steps first")
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        require(reader.fieldnames is not None, f"Empty CSV: {relative_path}")
        rows = list(reader)
    require(rows, f"No data rows in {relative_path}")
    return rows


def as_int(row: dict, key: str) -> int:
    return int(row[key])


def close(actual: float, expected: float, label: str, *, atol: float = 1e-8) -> None:
    require(math.isclose(float(actual), float(expected), rel_tol=1e-10, abs_tol=atol),
            f"{label}: generated {actual}, recomputed {expected}")


def linear_percentile(values: list[float], percentile: int) -> float:
    ordered = sorted(values)
    require(bool(ordered), "Cannot calculate a percentile from empty data")
    pos = (len(ordered) - 1) * percentile / 100
    left = math.floor(pos)
    fraction = pos - left
    return ordered[left] + fraction * (ordered[min(left + 1, len(ordered) - 1)] - ordered[left])


def stats(values: list[float]) -> dict[str, float]:
    require(bool(values), "No successful RTT measurements")
    return {
        "min_ms": min(values),
        "mean_ms": statistics.fmean(values),
        "median_ms": statistics.median(values),
        "p95_ms": linear_percentile(values, 95),
        "p99_ms": linear_percentile(values, 99),
        "max_ms": max(values),
        "sd_ms": statistics.stdev(values) if len(values) > 1 else float("nan"),
        "pct_rtt_over100": 100 * sum(v > 100 for v in values) / len(values),
    }


def run_deltas(seq_rtt: list[tuple[int, float]]) -> list[float]:
    pairs = sorted(seq_rtt)
    return [abs(b[1] - a[1]) for a, b in zip(pairs, pairs[1:]) if b[0] - a[0] == 1]


def compare_stats(row: dict, expected: dict, context: str) -> None:
    for key, value in expected.items():
        if isinstance(value, int):
            require(int(row[key]) == value, f"{context}.{key}: generated {row[key]}, expected {value}")
        elif isinstance(value, float):
            close(float(row[key]), value, f"{context}.{key}")


def check_png(relative_path: str) -> None:
    path = ROOT / relative_path
    require(path.is_file(), f"Missing figure: {relative_path}")
    require(path.stat().st_size > 10000, f"Figure is unexpectedly small: {relative_path}")
    with path.open("rb") as handle:
        header = handle.read(24)
    require(len(header) == 24 and header[:8] == b"\x89PNG\r\n\x1a\n" and header[12:16] == b"IHDR",
            f"Not a valid PNG header: {relative_path}")
    width, height = struct.unpack(">II", header[16:24])
    require(width >= 400 and height >= 250, f"Unexpected PNG dimensions: {relative_path}")


def main() -> None:
    raw_files = {p.name: p for p in RAW_DIR.glob("*.txt")}
    require(bool(raw_files), "No raw TXT logs in 01_Raw_Data")
    checksum_path = RAW_DIR / "SHA256SUMS.sha256"
    require(checksum_path.is_file(), "Missing SHA256SUMS.sha256 checksum manifest")
    expected_hashes = {}
    for line in checksum_path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            digest, filename = line.split("  ", 1)
            require(len(digest) == 64, f"Malformed checksum line for {filename}")
            require(filename not in expected_hashes, f"Duplicate checksum entry {filename}")
            expected_hashes[filename] = digest
    require(set(expected_hashes) == set(raw_files), "Raw filenames differ from checksum manifest")
    for name, raw_file in raw_files.items():
        require(hashlib.sha256(raw_file.read_bytes()).hexdigest() == expected_hashes[name],
                f"Raw file has changed relative to checksum manifest: {name}")

    runs = read_csv(RUN_CSV)
    packets = read_csv(PACKET_CSV)
    events = read_csv(EVENT_CSV)
    groups = read_csv(GROUP_CSV)
    per_run = read_csv(RUN_STATS_CSV)

    run_by_id: dict[str, dict] = {}
    grouped_runs: dict[tuple[str, str, str], list[dict]] = defaultdict(list)
    raw_names_seen = set()
    for run in runs:
        rid = run["run_id"]
        require(rid not in run_by_id, f"Repeated run_id: {rid}")
        run_by_id[rid] = run
        filename = run["file"]
        require(filename in raw_files, f"Run {rid} references absent raw file {filename}")
        raw_names_seen.add(filename)
        digest = hashlib.sha256(raw_files[filename].read_bytes()).hexdigest()
        require(run["raw_sha256"] == digest, f"Raw-file checksum mismatch for {filename}")
        sent, received, lost = (as_int(run, key) for key in ("sent", "received", "lost"))
        require(sent > 0 and sent == received + lost, f"Invalid sent/received/lost accounting in {rid}")
        require(as_int(run, "duplicates") >= 0 and as_int(run, "timeout_messages") >= 0,
                f"Invalid duplicate/timeout counts in {rid}")
        require(run["location"] in ("Warsaw", "Ivano-Frankivsk"), f"Unknown location in {rid}")
        require(run["network"] in NETWORKS and run["provider"] in PROVIDERS,
                f"Unknown network/provider in {rid}")
        grouped_runs[(run["location"], run["network"], run["provider"])].append(run)
    require(raw_names_seen == set(raw_files), "Some original TXT files have no parsed runs")

    values_by_run: dict[str, list[tuple[int, float]]] = defaultdict(list)
    values_by_group: dict[tuple[str, str, str], list[float]] = defaultdict(list)
    for packet in packets:
        rid = packet["run_id"]
        require(rid in run_by_id, f"Packet references unknown run_id: {rid}")
        run = run_by_id[rid]
        for field in ("file", "location", "network", "provider", "endpoint"):
            require(packet[field] == run[field], f"{rid} packet has mismatched {field}")
        seq = as_int(packet, "seq")
        rtt = float(packet["rtt_ms"])
        require(seq >= 0 and math.isfinite(rtt) and rtt >= 0, f"Invalid RTT or seq in {rid}")
        values_by_run[rid].append((seq, rtt))
        values_by_group[(run["location"], run["network"], run["provider"])].append(rtt)

    event_types = Counter()
    events_by_run: dict[str, Counter] = defaultdict(Counter)
    packet_counter = Counter((rid, seq, rtt) for rid, pairs in values_by_run.items() for seq, rtt in pairs)
    event_unique_counter = Counter()
    for event in events:
        rid = event["run_id"]
        require(rid in run_by_id, f"Event references unknown run_id {rid}")
        typ = event["event_type"]
        require(typ in ("unique_reply", "duplicate", "timeout_message"), f"Unknown event type {typ}")
        event_types[typ] += 1
        events_by_run[rid][typ] += 1
        if typ == "unique_reply":
            event_unique_counter[(rid, as_int(event, "seq"), float(event["rtt_ms"]))] += 1
    require(event_unique_counter == packet_counter, "Unique-reply events differ from per_packet.csv")

    for rid, run in run_by_id.items():
        samples = values_by_run[rid]
        require(len(samples) == as_int(run, "received"), f"{rid}: packet count disagrees with run metadata")
        require(len({seq for seq, _ in samples}) == len(samples), f"{rid}: duplicate seq in unique packet CSV")
        require(events_by_run[rid]["unique_reply"] == len(samples), f"{rid}: reply event count mismatch")
        require(events_by_run[rid]["duplicate"] == as_int(run, "duplicates"),
                f"{rid}: duplicate events mismatch")
        require(events_by_run[rid]["timeout_message"] == as_int(run, "timeout_messages"),
                f"{rid}: timeout events mismatch")

    run_summary_by_id = {r["run_id"]: r for r in per_run}
    require(len(run_summary_by_id) == len(per_run) == len(runs), "Incorrect number of per-run summary rows")
    for rid, run in run_by_id.items():
        require(rid in run_summary_by_id, f"Missing per-run statistics for {rid}")
        row = run_summary_by_id[rid]
        for field in ("file", "location", "network", "provider", "endpoint"):
            require(row[field] == run[field], f"{rid}: per-run summary differs in {field}")
        seq_rtt = values_by_run[rid]
        values = [value for _, value in seq_rtt]
        deltas = run_deltas(seq_rtt)
        expected = stats(values)
        expected.update({"sent": as_int(run, "sent"), "received": as_int(run, "received"),
                         "lost": as_int(run, "lost"), "n_rtt": len(values),
                         "duplicates": as_int(run, "duplicates"),
                         "timeout_messages": as_int(run, "timeout_messages"),
                         "loss_pct": 100 * as_int(run, "lost") / as_int(run, "sent")})
        if deltas:
            expected["mean_abs_consec_delta_ms"] = statistics.fmean(deltas)
            expected["median_abs_consec_delta_ms"] = statistics.median(deltas)
        compare_stats(row, expected, f"per_run[{rid}]")

    group_by_key = {}
    for row in groups:
        key = (row["location"], row["network"], row["provider"])
        require(key not in group_by_key, f"Repeated group: {key}")
        group_by_key[key] = row
    require(set(group_by_key) == set(grouped_runs), "group_summary.csv groups differ from run metadata")

    for key, group_runs in grouped_runs.items():
        row = group_by_key[key]
        values = values_by_group[key]
        expected = stats(values)
        sent = sum(as_int(r, "sent") for r in group_runs)
        received = sum(as_int(r, "received") for r in group_runs)
        lost = sum(as_int(r, "lost") for r in group_runs)
        run_means = [statistics.fmean(v for _, v in values_by_run[r["run_id"]]) for r in group_runs]
        deltas = [delta for r in group_runs for delta in run_deltas(values_by_run[r["run_id"]])]
        expected.update({"runs": len(group_runs), "sent": sent, "received": received,
                         "lost": lost, "loss_pct": 100 * lost / sent,
                         "duplicates": sum(as_int(r, "duplicates") for r in group_runs),
                         "run_mean_median_ms": statistics.median(run_means),
                         "run_mean_sd_ms": statistics.stdev(run_means),
                         "max_run_mean_ms": max(run_means)})
        if deltas:
            expected["mean_abs_consec_delta_ms"] = statistics.fmean(deltas)
            expected["median_abs_consec_delta_ms"] = statistics.median(deltas)
        compare_stats(row, expected, f"group_summary[{key}]")

    total_table_rows = 0
    for location, name in (("Warsaw", "table6_warsaw"), ("Ivano-Frankivsk", "table7_ivano_frankivsk")):
        table = read_csv(f"03_Summary_Tables/{name}.csv")
        expected_groups = {key: row for key, row in group_by_key.items() if key[0] == location}
        require(len(table) == len(expected_groups), f"{name}: incorrect number of rows")
        seen = set()
        for item in table:
            key = (location, item["Network"], item["Cloud"])
            require(key in expected_groups and key not in seen, f"{name}: wrong/repeated row {key}")
            seen.add(key)
            source = expected_groups[key]
            require(int(item["Runs"]) == int(source["runs"]), f"{name} {key}: runs mismatch")
            for display, field in (("Mean", "mean_ms"), ("Median", "median_ms"),
                                   ("P95", "p95_ms"), ("P99", "p99_ms")):
                require(item[display] == f"{float(source[field]):.1f}",
                        f"{name} {key}: {display} differs from freshly calculated summary")
            require(item["Loss"] == f"{float(source['loss_pct']):.2f}%",
                    f"{name} {key}: loss differs from freshly calculated summary")
            require(int(item["DUP"]) == int(source["duplicates"]), f"{name} {key}: duplicate count mismatch")
        total_table_rows += len(table)

    run_level = read_csv("03_Summary_Tables/run_level_diagnostics.csv")
    cluster = read_csv("03_Summary_Tables/run_level_bootstrap_summary.csv")
    require(len(run_level) == len(runs), "Incorrect number of run-level diagnostic rows")
    level_by_id = {row["run_id"]: row for row in run_level}
    require(set(level_by_id) == set(run_by_id), "Run-level diagnostic IDs mismatch")
    for rid, raw_run in run_by_id.items():
        row = level_by_id[rid]
        v = [value for _, value in values_by_run[rid]]
        close(row["mean_rtt_ms"], statistics.fmean(v), f"run_level[{rid}].mean")
        close(row["median_rtt_ms"], statistics.median(v), f"run_level[{rid}].median")
        close(row["p95_rtt_ms"], linear_percentile(v,95), f"run_level[{rid}].p95")
        close(row["p99_rtt_ms"], linear_percentile(v,99), f"run_level[{rid}].p99")
        close(row["loss_percent"], 100 * as_int(raw_run,"lost") / as_int(raw_run,"sent"),
              f"run_level[{rid}].loss_percent")
    require(len(cluster) == len(groups), "Run-level bootstrap groups mismatch")
    level_by_group = defaultdict(list)
    for row in run_level:
        level_by_group[(row["location"],row["network"],row["provider"])].append(row)
    for row in cluster:
        key = (row["location"],row["network"],row["provider"])
        require(key in level_by_group, f"Unexpected bootstrap group {key}")
        values = level_by_group[key]
        require(int(row["runs"]) == len(values), f"Bootstrap run count mismatch {key}")
        require(int(row["bootstrap_resamples"]) > 0, f"No bootstrap resamples for {key}")
        for source,target in (("mean_rtt_ms","mean_of_run_means"),
                              ("median_rtt_ms","mean_of_run_medians"),
                              ("p95_rtt_ms","mean_of_run_p95s"),
                              ("loss_percent","mean_run_loss_pct"),
                              ("jitter_abs_adjacent_rtt_ms","mean_run_jitter_ms")):
            avg = statistics.fmean(float(it[source]) for it in values)
            close(row[target], avg, f"bootstrap[{key}].{target}")
            lo,hi = float(row[target+"_ci_low"]),float(row[target+"_ci_high"])
            require(math.isfinite(lo) and math.isfinite(hi) and lo <= hi,
                    f"Invalid confidence interval: {key}/{target}")
    diagnostic_groups = read_csv("03_Summary_Tables/run_level_diagnostic_summary.csv")
    require(len(diagnostic_groups) == len(level_by_group), "Diagnostic summary group count mismatch")
    checked = set()
    for summary in diagnostic_groups:
        key = (summary["location"], summary["network"], summary["provider"])
        require(key in level_by_group and key not in checked, f"Unexpected or duplicate diagnostics group {key}")
        checked.add(key)
        rows = level_by_group[key]
        require(int(summary["runs"]) == len(rows), f"Incorrect diagnostic run count {key}")
        close(summary["mean_run_jitter_proxy_ms"], statistics.fmean(float(r["jitter_abs_adjacent_rtt_ms"]) for r in rows),f"jitter {key}")
        close(summary["median_run_jitter_proxy_ms"], statistics.median(float(r["jitter_abs_adjacent_rtt_ms"]) for r in rows),f"median jitter {key}")
        for field_source,field_summary,reduce_fn in [
          ("loss_bursts","loss_bursts",sum),
          ("longest_loss_burst","maximum_loss_burst_packets",max),
          ("delay_bursts_100ms","delay_bursts_over_100ms",sum),
          ("longest_delay_burst","maximum_delay_burst_packets",max)]:
            require(int(summary[field_summary]) == reduce_fn(int(r[field_source]) for r in rows),
                    f"Incorrect {field_summary} {key}")
    for image_name in ("fig_warsaw.png", "fig_ivano.png", "fig_exceedance.png",
                       "fig_ecdf_warsaw.png", "fig_ccdf_warsaw.png",
                       "fig_ecdf_ivano.png", "fig_ccdf_ivano.png"):
        check_png(f"04_Figures/Figures/{image_name}")

    print("PASS: verification against raw files and recalculated data.")
    print(f"  Raw logs: {len(raw_files)}; runs: {len(runs)}; sent: {sum(as_int(r, 'sent') for r in runs):,}")
    print(f"  Unique replies: {len(packets):,}; non-replies: {sum(as_int(r, 'lost') for r in runs)}")
    print(f"  Duplicate events: {event_types['duplicate']}; timeout messages: {event_types['timeout_message']}")
    print(f"  Statistical groups: {len(groups)}; rows in Tables 6 + 7: {total_table_rows}; figures: 7")
    print("  Note: charts were checked for valid PNG output")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, ZeroDivisionError, AssertionError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        sys.exit(1)

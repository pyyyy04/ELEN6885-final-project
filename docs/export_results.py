"""Rebuild the site's results.json from the checked report CSVs (standard library).

Run python3 docs/export_results.py after verify_tables.py and verify_tests.py.
Penetration is expressed as an integer percentage. The "entry" metric counts
scheduled vehicles still awaiting entry, and "queue" is the mean halted count.
"""
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, stdev

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "cvtsc-signal-control"
METRICS = {
    "avg_wait": "wait",
    "avg_travel": "travel",
    "throughput": "throughput",
    "awaiting_entry": "entry",
    "avg_queue": "queue",
}
PERCENT = {0.1: 10, 0.3: 30, 0.5: 50, 1.0: 100}
EPISODES = list(range(20, 201, 20))


def records(name):
    with (DATA / name).open(newline="", encoding="utf-8-sig") as stream:
        for row in csv.DictReader(stream):
            row["pen"] = PERCENT[float(row["pen"])]
            yield row


def key(row):
    return row["demand"], row["method"], row["pen"]


def summary():
    settings = {}
    for row in records("table_results.csv"):
        metric = METRICS.get(row["metric"])
        if metric is None:
            continue
        n = int(row["n_runs"])
        group = settings.setdefault(key(row), {
            "demand": row["demand"], "method": row["method"], "pen": row["pen"],
            "n": n, "sd": {},
        })
        sd = float(row["sample_sd"]) if row["sample_sd"] else None
        if metric in group or n != group["n"] or (sd is None) != (n == 1):
            raise ValueError(f"Inconsistent summary: {key(row)} {metric}")
        group[metric] = float(row["mean"])
        group["sd"][metric] = sd
    if len(settings) != 49 or sum(s["n"] for s in settings.values()) != 320:
        raise ValueError("Expected 49 settings and 320 runs")
    if any(set(s["sd"]) != set(METRICS.values()) for s in settings.values()):
        raise ValueError("Incomplete summary metrics")
    return list(settings.values())


def curves():
    # Each checkpoint is a policy's average over the three learning-curve seeds.
    groups = defaultdict(list)
    for row in records("curves.csv"):
        groups[key(row)].append(row)
    expected = {(d, m, p) for d in ("med", "high")
                for m, p in (("dqn_full", 100), ("dqn_cv", 10), ("dqn_asym", 10))}
    if set(groups) != expected:
        raise ValueError("Expected the six learning curves in Figure 2")
    for (demand, method, pen), rows in groups.items():
        if sorted(int(r["seed"]) for r in rows) != list(range(10)):
            raise ValueError(f"Missing or repeated training seeds: {demand} {method}")
        samples = [[float(r[str(ep)]) for r in rows] for ep in EPISODES]
        yield dict(demand=demand, method=method, pen=pen, episodes=EPISODES,
                   mean=list(map(mean, samples)), sd=list(map(stdev, samples)))


def comparisons():
    result = []
    for row in records("test_results.csv"):
        row["n_per_method"] = int(row["n_per_method"])
        for name in ("mean_s", "reference_mean_s", "difference_s", "welch_p",
                     "paired_p", "welch_p_holm", "paired_p_holm"):
            row[name] = float(row[name])
        result.append(row)
    if Counter(r["family"] for r in result) != {"asym_vs_cv": 18, "iter": 24}:
        raise ValueError("Expected 18 primary and 24 supplementary tests")
    return result


if __name__ == "__main__":
    data = dict(summary=summary(), curves=list(curves()), tests=comparisons())
    payload = json.dumps(data, indent=2, allow_nan=False)
    (HERE / "results.json").write_text(payload + "\n", encoding="utf-8")
    print(", ".join(f"{len(rows)} {name}" for name, rows in data.items()))

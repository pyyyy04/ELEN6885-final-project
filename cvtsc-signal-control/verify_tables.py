"""Rebuild Tables 1, 2, 3, S1 and S2 and summarize the other controllers.

Python 3.9+ with only the standard library:
    python3 verify_tables.py [all_runs.csv] [table_results.csv]

The source CSV contains one row per run, already averaged over ten test
traffic seeds. The output has one row per demand, method, penetration and
metric. Sample SD is across training seeds and is blank for a single run.
The pen field follows the repository convention (1.0 for full-information
controllers and fixed time). Counts are per episode.
"""
import argparse
import csv
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
from statistics import mean, stdev

DEMANDS = {"low": "Low", "med": "Medium", "high": "High"}
PENS = (0.1, 0.3, 0.5)
MAIN = [("fixed", 1.0), ("mp", 1.0), ("dqn_full", 1.0)]
MAIN += [(m, p) for p in PENS for m in ("dqn_cv", "dqn_asym")]
EXTRA = [("mp_cv", p) for p in PENS]
A2C = [("a2c_full", 1.0)] + [(m, p) for p in PENS for m in ("a2c_cv", "a2c_asym")]
ITER = [("dqn_iter", p) for p in PENS]
UNITS = {"avg_wait": "s", "avg_travel": "s", "avg_queue": "vehicles",
         "throughput": "vehicles", "generated": "vehicles",
         "departed": "vehicles", "awaiting_entry": "vehicles"}


def design():
    """Map each of the 49 experimental settings to its expected run count."""
    groups = {}
    for d in DEMANDS:
        methods = MAIN + EXTRA
        if d == "med":
            methods += A2C
        if d in ("med", "high"):
            methods += ITER
        for method, pen in methods:
            algorithm = method.split("_")[0]
            groups[d, method, pen] = {"dqn": 10, "a2c": 5}.get(algorithm, 1)
    return groups


def read_runs(source, groups):
    runs = defaultdict(dict)
    with source.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            key = row["demand"], row["method"], float(row["pen"])
            seed = int(row["seed"])
            if key not in groups or seed not in range(groups[key]):
                raise ValueError(f"Unexpected configuration {key}, seed {seed}")
            if seed in runs[key]:
                raise ValueError(f"Repeated configuration {key}, seed {seed}")
            values = {m: Decimal(row[m]) for m in UNITS if m != "awaiting_entry"}
            # SUMO departure denotes entry onto the network, not trip completion.
            values["awaiting_entry"] = values["generated"] - values["departed"]
            if any(not x.is_finite() or x < 0 for x in values.values()):
                raise ValueError(f"Invalid measurement at {key}, seed {seed}")
            if values["throughput"] > values["departed"]:
                raise ValueError(f"More trips completed than entered at {key}, seed {seed}")
            runs[key][seed] = values
    for key, count in groups.items():
        missing = set(range(count)) - runs[key].keys()
        if missing:
            raise ValueError(f"Missing seeds at {key}: {sorted(missing)}")
    return runs


def summarize(runs, groups):
    stats = {}
    for key, n in groups.items():
        for metric in UNITS:
            sample = [runs[key][s][metric] for s in range(n)]
            stats[(*key, metric)] = mean(sample), stdev(sample) if n > 1 else None
    return stats


def export(output, groups, stats):
    with output.open("w", encoding="utf-8", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["demand", "method", "pen", "metric", "unit", "n_runs", "mean", "sample_sd"])
        for key, n in groups.items():
            for metric, unit in UNITS.items():
                mu, sd = stats[(*key, metric)]
                out.writerow([*key, metric, unit, n, mu, sd])


def display(stats):
    def cell(d, method_pen, metric, digits=1):
        mu, sd = stats[(d, *method_pen, metric)]
        value = f"{mu:.{digits}f}"
        return value if sd is None else f"{value} ± {sd:.{digits}f}"

    def label(method_pen):
        method, pen = method_pen
        return method if pen == 1 else f"{method} {pen:.0%}"

    def matrix(title, metric):
        print("\n" + title)
        print("Demand", *map(label, MAIN), sep="\t")
        for d, name in DEMANDS.items():
            print(name, *(cell(d, k, metric) for k in MAIN), sep="\t")

    print("Run means ± sample SD across training seeds. Single runs have no SD.")
    print("Awaiting entry = scheduled minus entered (generated minus departed).")
    matrix("Table 1. Waiting time (s)", "avg_wait")
    matrix("Table 2. Travel time (s)", "avg_travel")
    print("\nTable 3. High demand, vehicles per episode")
    print("Controller\tAwaiting entry\tCompleted")
    for k in [MAIN[1], MAIN[0], *MAIN[2:]]:
        print(label(k), cell("high", k, "awaiting_entry"),
              cell("high", k, "throughput", 0), sep="\t")
    matrix("Table S1. Completed trips per episode", "throughput")
    matrix("Table S2. Vehicles awaiting entry per episode", "awaiting_entry")
    for d, name in DEMANDS.items():
        print(name, "demand, scheduled per episode =", cell(d, MAIN[0], "generated"))
    print("\nAdditional results")
    print("Demand\tController\tWait (s)\tTravel (s)\tCompleted\tAwaiting entry")
    for d, name in DEMANDS.items():
        for k in EXTRA + A2C + ITER:
            if (d, *k, "avg_wait") in stats:
                metrics = ("avg_wait", "avg_travel", "throughput", "awaiting_entry")
                print(name, label(k), *(cell(d, k, m) for m in metrics), sep="\t")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, nargs="?", default=Path("all_runs.csv"))
    parser.add_argument("output", type=Path, nargs="?", default=Path("table_results.csv"))
    args = parser.parse_args()
    if args.source.resolve() == args.output.resolve():
        parser.error("Choose an output file different from the source.")
    groups = design()
    runs = read_runs(args.source, groups)
    stats = summarize(runs, groups)
    export(args.output, groups, stats)
    display(stats)
    print(f"\n{sum(groups.values())} runs, {len(groups)} settings, "
          f"{len(stats)} summaries written to {args.output}")


if __name__ == "__main__":
    main()

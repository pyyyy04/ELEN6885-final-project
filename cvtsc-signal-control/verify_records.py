"""Verify the packaged run archive, including the analyses quoted only in the text.

Run with Python 3.10+ from this directory. No third-party packages are needed.
Use --export DIRECTORY to write fresh CSVs into a new directory.
"""
import argparse
import csv
import json
import math
import statistics as stats
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
KEY = ("method", "pen", "demand", "seed")
METRICS = ("avg_wait", "avg_queue", "avg_travel", "throughput", "departed", "generated")
EPS = range(20, 201, 20)


def key(row):
    return row["method"], float(row["pen"]), row["demand"], int(row["seed"])


def check_number(x, y, label):
    if not math.isclose(float(x), float(y), rel_tol=1e-12, abs_tol=1e-12):
        raise ValueError(f"{label}: {x} differs from {y}")


def verify_and_read():
    main, other = {}, {}
    with zipfile.ZipFile(HERE / "run_records.zip") as archive:
        for path in sorted(archive.namelist()):
            directory, name = path.split("/")
            group = {"results": main, "results_oversat550": other}[directory]
            run = json.loads(archive.read(path))
            k = key(run["args"])
            m, p, d, seed = k
            if k in group or name != f"{m}_p{p:g}_{d}_s{seed}.json":
                raise ValueError(f"Unexpected or duplicated run {path}")
            tests = run["per_test_seed"]
            if len(tests) != 10:
                raise ValueError(f"Expected ten test seeds in {path}")
            for metric in METRICS:
                value = stats.mean(test[metric] for test in tests)
                check_number(value, run["mean"][metric], f"{path} {metric}")
            group[k] = run
    expected = {(m, p, "high", s) for m in ("dqn_cv", "dqn_asym")
                for p in (0.1, 0.3, 0.5) for s in range(10)}
    if len(main) != 320 or set(other) != expected:
        raise ValueError("Check the number and identity of archived runs")
    print("Verified six metrics for 380 records against 3,800 test episodes.")
    return main, other


def derive(main):
    means, curves = [], []
    for k, run in sorted(main.items()):
        m, p, d, seed = k
        fields = dict(zip(KEY, k))
        means.append({**fields, **run["mean"]})
        if d in ("med", "high") and (m, p) in {
            ("dqn_full", 1.0), ("dqn_cv", 0.1), ("dqn_asym", 0.1)
        }:
            by_episode = {c["ep"]: c["avg_wait"] for c in run["curve"]}
            curves.append({**fields, **{str(ep): by_episode[ep] for ep in EPS}})
    if len(curves) != 60:
        raise ValueError("Expected 60 learning curves")
    return means, curves


def compare_or_export(rows, basename, columns, directory):
    if directory:
        with (directory / basename).open("w", newline="", encoding="utf-8") as output:
            writer = csv.DictWriter(output, fieldnames=columns)
            writer.writeheader()
            writer.writerows(rows)
        print(f"Wrote {directory / basename}")
        return
    with (HERE / basename).open(newline="", encoding="utf-8") as csvfile:
        records = list(csv.DictReader(csvfile))
    index = {key(row): row for row in records}
    if len(index) != len(records) or set(index) != set(map(key, rows)):
        raise ValueError(f"Unexpected rows in {basename}")
    for row in rows:
        k = key(row)
        for field in columns:
            if field not in KEY:
                check_number(index[k][field], row[field], f"{basename} {k} {field}")
    print(f"Verified {len(rows)} rows in {basename}.")


def text_results(main, other):
    a2c = [main["a2c_cv", 0.1, "med", s] for s in range(5)]
    vectors = {tuple(t["avg_wait"] for t in r["per_test_seed"]) for r in a2c}
    values = [c["avg_wait"] for r in a2c for c in r["curve"] if c["ep"] >= 60]
    print(f"A2C, medium demand, 10% CVs: {len(vectors)} distinct test vectors in five runs.")
    print(f"Checkpoint means from episode 60 onward: {min(values):.1f} to {max(values):.1f} s.")
    excluded = stats.mean(1 - r["mean"]["departed"] / r["mean"]["generated"]
                          for r in other.values())
    print(f"Exploratory demand 550 only: {excluded:.2%} of vehicles still awaiting entry.")
    print("Penetration   Controller    Waiting (s)    Travel (s)")
    for p in (0.1, 0.3, 0.5):
        for m in ("dqn_cv", "dqn_asym"):
            runs = [other[m, p, "high", s]["mean"] for s in range(10)]
            wait, travel = [stats.mean(row[f] for row in runs) for f in ("avg_wait", "avg_travel")]
            print(f"{p:11.0%}   {m:<12}  {wait:10.2f}   {travel:10.2f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", type=Path, help="Write fresh CSVs to a new directory")
    args = parser.parse_args()
    primary, exploratory = verify_and_read()
    means, curves = derive(primary)
    if args.export:
        args.export.mkdir(parents=True, exist_ok=False)
    compare_or_export(means, "all_runs.csv", KEY + METRICS, args.export)
    compare_or_export(curves, "curves.csv", ["demand", "method", "pen", "seed",
                                              *map(str, EPS)], args.export)
    text_results(primary, exploratory)


if __name__ == "__main__":
    main()

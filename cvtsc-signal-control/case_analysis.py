"""Run python3 case_analysis.py beside run_records.zip to rebuild case_analysis.csv.

A reversal requires DQN-full to have strictly shorter waiting time, longer
travel time AND fewer completed trips than Max-Pressure on the same traffic
seed. The illustration is the lowest high-demand test seed on which all ten
DQN models show a reversal. Every high-demand seed is reported, including
counterexamples. These are descriptive counts, not independent observations:
each policy is reused across scenarios and each scenario shares one baseline.
"""

import csv
import json
from pathlib import Path
from statistics import mean, stdev
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
TRAIN = range(10)
TEST = range(1000, 1010)  # per_test_seed order in run_experiment.py


def read(archive, demand, method, seed):
    name = f"results/{method}_p1_{demand}_s{seed}.json"
    run = json.loads(archive.read(name))
    args, tests = run["args"], run["per_test_seed"]
    if (args["method"], args["pen"], args["demand"], args["seed"]) != (method, 1, demand, seed):
        raise ValueError(f"Unexpected configuration in {name}")
    if len(tests) != len(TEST):
        raise ValueError(f"Expected ten test episodes in {name}")
    return [dict(wait_s=t["avg_wait"], travel_s=t["avg_travel"],
                 completed=t["throughput"], awaiting=t["generated"] - t["departed"],
                 scheduled=t["generated"]) for t in tests]


def reversal(dqn, mp):
    return (dqn["wait_s"] < mp["wait_s"] and dqn["travel_s"] > mp["travel_s"]
            and dqn["completed"] < mp["completed"])


def summarize(archive, demand):
    baseline = read(archive, demand, "mp", 0)
    models = [read(archive, demand, "dqn_full", s) for s in TRAIN]
    rows = []
    for i, traffic_seed in enumerate(TEST):
        mp = baseline[i]
        trials = [model[i] for model in models]
        if any(t["scheduled"] != mp["scheduled"] for t in trials):
            raise ValueError(f"Unmatched demand on test seed {traffic_seed}")
        row = dict(demand=demand, test_seed=traffic_seed, scheduled=mp["scheduled"],
                   n_models=len(trials))
        averages = {}
        for metric in ("wait_s", "travel_s", "completed", "awaiting"):
            values = [t[metric] for t in trials]
            row[f"mp_{metric}"] = mp[metric]
            averages[metric] = row[f"dqn_mean_{metric}"] = mean(values)
            row[f"dqn_sd_{metric}"] = stdev(values)
        row["mean_reversal"] = int(reversal(averages, mp))
        row["reversals"] = sum(reversal(t, mp) for t in trials)
        row["fraction"] = row["reversals"] / len(trials)
        rows.append(row)
    print(f"{demand}: {sum(r['reversals'] for r in rows)}/100 model-scenario pairs, "
          f"{sum(r['mean_reversal'] for r in rows)}/10 scenarios using model means.")
    return rows


def main():
    with ZipFile(HERE / "run_records.zip") as archive:
        for demand in ("low", "med"):
            summarize(archive, demand)
        rows = summarize(archive, "high")
    example = next((r["test_seed"] for r in rows if r["reversals"] == len(TRAIN)), None)
    print(f"First unanimous high-demand reversal: {example}")
    for row in rows:
        row["illustration"] = int(row["test_seed"] == example)
    with (HERE / "case_analysis.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()

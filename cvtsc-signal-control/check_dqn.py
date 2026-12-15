"""Check medium demand at 30% CVs against Tables 1 and 2, then optionally retrain."""
import argparse
import csv
import json
import math
import os
import platform
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from importlib.metadata import version
from pathlib import Path
from statistics import mean, stdev
from zipfile import ZipFile

from run_experiment import read_run, run_name, validate_run

HERE = Path(__file__).resolve().parent
JOBS = [(m, s) for m in ("dqn_asym", "dqn_cv") for s in range(10)]
FOCUS = JOBS[0]


def config(job):
    method, seed = job
    return method, 0.3, "med", seed


def summarize(runs, label, reference=None):
    print(f"{label}: seconds, mean +/- sample SD across training seeds")
    for method in ("dqn_asym", "dqn_cv"):
        for metric in ("avg_wait", "avg_travel"):
            values = [runs[method, s]["mean"][metric] for s in range(10)]
            stats = mean(values), stdev(values)
            if reference is not None:
                row = reference[method, metric]
                expected = float(row["mean"]), float(row["sample_sd"])
                if int(row["n_runs"]) != 10 or not all(
                    math.isclose(x, y, rel_tol=1e-12) for x, y in zip(stats, expected)
                ):
                    raise ValueError(f"Archive and table disagree for {method}, {metric}")
            print(f"  {method:9} {metric:11} {stats[0]:.4f} +/- {stats[1]:.4f}")


def archive():
    runs = {}
    with ZipFile(HERE / "run_records.zip") as z:
        for job in JOBS:
            args = config(job)
            run = json.loads(z.read("results/" + run_name(*args)))
            validate_run(run, *args, 200)
            runs[job] = run
    with (HERE / "table_results.csv").open(newline="", encoding="utf-8") as f:
        table = {(r["method"], r["metric"]): r for r in csv.DictReader(f)
                 if r["demand"] == "med" and float(r["pen"]) == 0.3}
    summarize(runs, "Archive", table)
    print("Verified 20 archived runs (200 test episodes) against table_results.csv.")
    print(f'Archived asymmetric seed 0 wait: {runs[FOCUS]["mean"]["avg_wait"]:.6f} s')
    return runs


def train(job, folder):
    method, pen, demand, seed = config(job)
    cmd = [sys.executable, str(HERE / "run_experiment.py"), "--method", method,
           "--pen", str(pen), "--demand", demand, "--seed", str(seed),
           "--episodes", "200", "--out", str(folder)]
    subprocess.run(cmd, check=True, cwd=HERE, stdout=subprocess.DEVNULL)
    path = folder / run_name(*config(job))
    return read_run(path, *config(job), 200)


def retrain(args, saved, root):
    import sumo
    os.environ["SUMO_HOME"] = str(sumo.SUMO_HOME)
    env = dict(python=platform.python_version(), system=platform.system(),
               machine=platform.machine(), **{p: version(p) for p in
               ("torch", "numpy", "libsumo", "eclipse-sumo", "traci")})
    print("Retraining environment:", env, flush=True)
    (root / "environment.json").write_text(json.dumps(env, indent=2), encoding="utf-8")
    jobs = JOBS if args.retrain == "all" else [FOCUS]
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {j: pool.submit(train, j, root / "fresh") for j in jobs}
        repeat = pool.submit(train, FOCUS, root / "repeat")
        fresh = {j: f.result() for j, f in futures.items()}
        second = repeat.result()
    first = fresh[FOCUS]
    for key in ("curve", "per_test_seed", "mean"):
        if first[key] != second[key]:
            raise ValueError(f"Independent seed 0 runs differ in {key}")
    print(f'Fresh asymmetric seed 0 wait: {first["mean"]["avg_wait"]:.6f} s')
    print("Fresh runs agree on all 11 checkpoints, 10 test episodes and six means.")
    old = saved[FOCUS]
    diff = next((x["ep"] for x, y in zip(old["curve"], first["curve"]) if x != y), None)
    print("First differing checkpoint vs archive:", diff)
    print("All seed 0 test metrics match archive:", first["per_test_seed"] == old["per_test_seed"])
    if args.retrain == "all":
        summarize(fresh, "Independent retraining")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--retrain", choices=("one", "all"),
                        help="Repeat asymmetric seed 0 twice, or also run both ten-seed groups")
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--out", type=Path, help="Keep new records in a new directory")
    args = parser.parse_args()
    if args.workers < 1 or (args.out and not args.retrain):
        parser.error("Use positive --workers and supply --out only with --retrain")
    saved = archive()
    if args.retrain:
        if args.out:
            if args.out.exists():
                parser.error("--out must be a new directory")
            args.out.mkdir(parents=True)
            retrain(args, saved, args.out.resolve())
        else:
            with tempfile.TemporaryDirectory() as tmp:
                retrain(args, saved, Path(tmp))


if __name__ == "__main__":
    main()

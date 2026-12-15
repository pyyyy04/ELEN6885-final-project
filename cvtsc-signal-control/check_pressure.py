"""Replay the archived Max-Pressure runs and test exact integer tie breaking.

Run python check_pressure.py with the SUMO dependencies installed.
This diagnostic reads run_records.zip and writes no experiment records.
"""
import json
from pathlib import Path
from statistics import fmean
from zipfile import ZipFile

import numpy as np

from baselines import mp_action, run_mp
from run_experiment import METRICS, TEST_SEEDS, run_name, validate_run
from simenv import IntersectionEnv, LANE_CAP


def integer_totals(env):
    # Undo normalization separately for each lane before adding the counts.
    n, s, w, e = np.rint(env.last_cv[0:8:2] * LANE_CAP).astype(int)
    return n + s, w + e


def integer_action(env):
    ns, ew = integer_totals(env)
    return 0 if ns >= ew else 1


def main():
    ties = east_west = checked = changed = 0
    high_full = []

    def observe(env):
        nonlocal ties, east_west
        action = mp_action(env)
        # Count ties only on the original trajectory and when either choice is legal.
        if env.min_green <= env.green_t < env.max_green:
            ns, ew = integer_totals(env)
            if ns == ew:
                ties += 1
                east_west += action == 1
        return action

    with ZipFile(Path(__file__).with_name("run_records.zip")) as archive:
        for demand in ("low", "med", "high"):
            for pen in (1.0, 0.1, 0.3, 0.5):
                method, mode = ("mp", "full") if pen == 1 else ("mp_cv", "cv")
                config = method, pen, demand, 0
                name = run_name(*config)
                run = json.loads(archive.read("results/" + name))
                validate_run(run, *config, 200)
                env = IntersectionEnv(demand=demand, pen=pen, obs_mode=mode)
                try:
                    for seed, saved in zip(TEST_SEEDS, run["per_test_seed"], strict=True):
                        original = run_mp(env, seed, policy=observe)
                        for key in METRICS:
                            if original[key] != saved[key]:
                                raise ValueError(f"{name}, seed {seed}, {key}: "
                                                 f"{original[key]} differs from archive {saved[key]}")
                        checked += 1
                        integer = run_mp(env, seed, policy=integer_action)
                        changed += any(original[k] != integer[k] for k in METRICS)
                        if demand == "high" and method == "mp":
                            high_full.append((original, integer))
                finally:
                    env.close()
                    Path(env.tmp).rmdir()

    print(f"All six archived metrics matched in {checked} Max-Pressure episodes.")
    print(f"Float32 selected east–west in {east_west}/{ties} unforced integer ties.")
    print(f"Integer counts changed at least one metric in {changed}/{checked} episodes.")
    print("High demand, full observations (mean across ten traffic seeds)")
    print("Metric           Float32    Integer")
    for key in ("avg_wait", "avg_travel", "throughput"):
        old = fmean(row[key] for row, _ in high_full)
        new = fmean(row[key] for _, row in high_full)
        print(f"{key:<14} {old:9.3f}  {new:9.3f}")


if __name__ == "__main__":
    main()

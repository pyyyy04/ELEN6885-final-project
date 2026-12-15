"""Compare archived CV-only A2C outcomes with five-second greens at medium demand.

Use --retrain to inspect the greedy requests of a fresh seed-0 policy.
This diagnostic requires SUMO and writes no experiment records.
"""
import argparse
import json
from pathlib import Path
from statistics import fmean
from zipfile import ZipFile

from run_experiment import CURVE_SEEDS, METRICS, TEST_SEEDS, evaluate, run_name, validate_run


def archived_tests():
    """Test rows follow TEST_SEEDS in run_experiment.evaluate."""
    with ZipFile(Path(__file__).with_name("run_records.zip")) as archive:
        for seed in range(5):
            config = ("a2c_cv", 0.1, "med", seed)
            run = json.loads(archive.read("results/" + run_name(*config)))
            validate_run(run, *config, 200)
            yield from run["per_test_seed"]


def compare(label, rows, fixed):
    pairs = list(zip(rows, fixed, strict=True))
    matches = sum(all(a[k] == b[k] for k in METRICS) for a, b in pairs)
    print(f"{label}: {matches}/{len(pairs)} episodes match the 5 s rule exactly on all six metrics.")
    print("Metric          A2C mean   Fixed mean   Max abs. difference")
    for k in METRICS:
        error = max(abs(a[k] - b[k]) for a, b in pairs)
        print(f"{k:<12} {fmean(a[k] for a, _ in pairs):11.6f} "
              f"{fmean(b[k] for _, b in pairs):12.6f}   {error:.6g}")


def retrain(env):
    """Follow diagnostics.train(('a2c_cv', 0.001, 0)), retaining the model."""
    import numpy as np
    import torch
    from agents import A2C

    torch.set_num_threads(1)
    torch.manual_seed(0)
    np.random.seed(0)
    agent = A2C("cv", seed=0, lr=0.001)
    for ep in range(200):
        obs = env.reset(100000 + ep)
        done = False
        while not done:
            action = agent.act(obs)
            full = env.last_full
            nxt, reward, done, _ = env.step(action)
            agent.store(obs, full, action, reward, done)
            obs = nxt
        agent.update()
        if ep == 0 or (ep + 1) % 20 == 0:
            evaluate(env, agent, CURVE_SEEDS)
    return agent


def audit_requests(env, agent):
    tests = []
    switches = choices = forced = 0
    for seed in TEST_SEEDS:
        obs = env.reset(seed)
        done = False
        while not done:
            action = agent.act(obs, greedy=True)
            # Read the request before step() applies minimum/maximum green.
            if env.min_green <= env.green_t < env.max_green:
                choices += 1
                switches += int(action != env.g)
            else:
                forced += 1
            obs, _, done, _ = env.step(action)
        tests.append(env.metrics())
    print(f"Fresh seed 0 requested switches at {switches}/{choices} free decisions "
          f"({forced} forced decisions excluded).")
    return tests


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--retrain", action="store_true", help="Train and inspect one new A2C policy")
    args = parser.parse_args()
    from baselines import run_fixed
    from simenv import IntersectionEnv

    env = IntersectionEnv(demand="med", pen=0.1, obs_mode="cv")
    try:
        fixed = [run_fixed(env, seed, green=5) for seed in TEST_SEEDS]
        compare("Archived A2C (5 training seeds × 10 traffic seeds)", archived_tests(), fixed * 5)
        print("The archive records outcomes only. It cannot establish which actions were requested.")
        if args.retrain:
            compare("Fresh A2C", audit_requests(env, retrain(env)), fixed)
    finally:
        env.close()


if __name__ == "__main__":
    main()

"""Supplementary replication at medium demand and 10% penetration.

Default: summarize the supplied diagnostic data. Use --train to repeat the
separate runs, never overwriting the original 320 records or their summaries.
"""
import argparse
import csv
import math
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import mean, stdev

from run_experiment import CURVE_SEEDS, TEST_SEEDS, evaluate

RATES = (0.0005, 0.001, 0.002)
METHODS = ("dqn_cv", "dqn_asym", "a2c_cv")
JOBS = [(m, lr, s) for m in METHODS
        for lr in (RATES if m.startswith("dqn") else (0.001,)) for s in range(3)]


def train(job):
    import numpy as np
    import torch
    from agents import DQN, A2C
    from simenv import IntersectionEnv
    torch.set_num_threads(1)
    method, rate, seed = job
    kind, mode = method.split("_")
    torch.manual_seed(seed)
    np.random.seed(seed)
    agent = (DQN if kind == "dqn" else A2C)(mode, seed=seed, lr=rate)
    env = IntersectionEnv(demand="med", pen=0.1, obs_mode="cv")
    args = dict(method=method, learning_rate=rate, seed=seed)
    records = []
    try:
        for ep in range(200):
            if kind == "dqn":
                agent.eps = max(0.05, 1.0 - ep / 80)
            obs = env.reset(100000 + 1000 * seed + ep)
            done, total = False, 0.0
            while not done:
                action = agent.act(obs)
                full = env.last_full
                nxt, reward, done, _ = env.step(action)
                agent.store(obs, full, action, reward, done)
                total += reward
                obs = nxt
            update = agent.update()
            if kind == "dqn":
                loss = update  # None until replay warm-up completes.
                p = agent.eps / 2
                entropy = -p * math.log(p) - (1 - p) * math.log(1 - p)
            else:
                loss, entropy = update
            wait = None
            if ep == 0 or (ep + 1) % 20 == 0:
                wait = evaluate(env, agent, CURVE_SEEDS)[0]["avg_wait"]
            records.append(dict(**args, episode=ep+1, train_return=total,
                                loss=loss, entropy_nats=entropy, checkpoint_wait_s=wait))
        _, tests = evaluate(env, agent, TEST_SEEDS)
    finally:
        env.close()
    print(method, rate, seed, "done", flush=True)
    return records, [dict(**args, test_seed=s, **row) for s, row in zip(TEST_SEEDS, tests)]


def write_rows(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def summarize(folder):
    with (folder / "diagnostic_tests.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    with (folder / "diagnostic_traces.csv").open(encoding="utf-8", newline="") as f:
        traces = list(csv.DictReader(f))
    def key(r):
        return r["method"], float(r["learning_rate"]), int(r["seed"])
    for data, field, ids in ((rows, "test_seed", TEST_SEEDS), (traces, "episode", range(1, 201))):
        if sorted((key(r), int(r[field])) for r in data) != sorted((j, i) for j in JOBS for i in ids):
            raise ValueError("Incomplete diagnostic data")
    print("Treatment       LR     Mean wait ± SD     Mean travel ± SD (seconds)")
    for m, rate in dict.fromkeys(j[:2] for j in JOBS):
        measures = []
        for metric in ("avg_wait", "avg_travel"):
            values = [mean(float(r[metric]) for r in rows if key(r) == (m, rate, s)) for s in range(3)]
            measures.append(f"{mean(values):6.2f} ± {stdev(values):5.2f}")
        print(f"{m:<11} {rate:7.4f}    {measures[0]}      {measures[1]}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train", action="store_true")
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--folder", type=Path, help="Directory containing the two diagnostic CSVs")
    args = parser.parse_args()
    folder = args.folder or (Path("new_diagnostics") if args.train else Path("."))
    if args.train:
        folder.mkdir(exist_ok=False, parents=True)
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            runs = list(pool.map(train, JOBS))
        write_rows(folder / "diagnostic_traces.csv", [r for trace, _ in runs for r in trace])
        write_rows(folder / "diagnostic_tests.csv", [r for _, tests in runs for r in tests])
    summarize(folder)

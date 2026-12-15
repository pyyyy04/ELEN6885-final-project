"""Train one (method, penetration, demand, seed) configuration and evaluate on shared test seeds.
Usage: python run_experiment.py --method a2c_asym --pen 0.3 --demand med --seed 0 --episodes 200
Methods: fixed, mp, mp_cv, a2c_full, a2c_cv, a2c_asym, dqn_full, dqn_cv, dqn_asym, dqn_iter
Output: results/<method>_p<pen>_<demand>_s<seed>.json  (skipped after validation)
"""
import argparse
import json
import math
import os
from pathlib import Path
from statistics import fmean
import tempfile
import time

TEST_SEEDS = list(range(1000, 1010))
CURVE_SEEDS = list(range(2000, 2003))
METHODS = ("fixed", "mp", "mp_cv", "a2c_full", "a2c_cv", "a2c_asym",
           "dqn_full", "dqn_cv", "dqn_asym", "dqn_iter")

METRICS = ("avg_wait", "avg_queue", "avg_travel", "throughput", "departed", "generated")


def run_name(method, pen, demand, seed):
    return f"{method}_p{pen:g}_{demand}_s{seed}.json"


def validate_run(run, method, pen, demand, seed, episodes):
    """Validate both resumable records and inputs to aggregate.py."""
    args = run["args"]
    fields = ("method", "pen", "demand", "seed", "episodes")
    if tuple(args[k] for k in fields) != (method, pen, demand, seed, episodes):
        raise ValueError("saved configuration differs from requested run")
    tests, curve = run["per_test_seed"], run["curve"]
    if len(tests) != len(TEST_SEEDS):
        raise ValueError("expected ten test episodes")
    expected = []
    if method.startswith(("a2c_", "dqn_")):
        length = episodes * (3 if method == "dqn_iter" else 1)
        expected = [1, *range(20, length + 1, 20)]
    if [r["ep"] for r in curve] != expected:
        raise ValueError("missing or unexpected learning-curve checkpoints")
    for row in [*tests, *curve]:
        if any(not math.isfinite(row[k]) or row[k] < 0 for k in METRICS):
            raise ValueError("invalid measurement")
        if not row["throughput"] <= row["departed"] <= row["generated"]:
            raise ValueError("inconsistent vehicle counts")
    for name in METRICS:
        actual = fmean(row[name] for row in tests)
        if not math.isclose(actual, run["mean"][name], rel_tol=1e-12, abs_tol=1e-12):
            raise ValueError(f"inconsistent mean for {name}")


def read_run(path, method, pen, demand, seed, episodes):
    try:
        run = json.loads(path.read_text(encoding="utf-8"))
        validate_run(run, method, pen, demand, seed, episodes)
    except (ValueError, KeyError, TypeError, OverflowError) as exc:
        raise ValueError(f"Invalid run {path}: {exc}. Use a fresh output directory "
                         "or move the invalid record aside and retry.") from exc
    return run


def write_run(path, run):
    # The final name becomes visible only after serialization and close succeed.
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        staged = Path(tmp) / path.name
        with staged.open("w", encoding="utf-8") as f:
            json.dump(run, f, indent=1, allow_nan=False)
        os.replace(staged, path)


def evaluate(env, agent, seeds):
    import numpy as np
    ms = []
    for s in seeds:
        o = env.reset(s); done = False
        while not done:
            o, _, done, _ = env.step(agent.act(o, greedy=True))
        ms.append(env.metrics())
    return {k: float(np.mean([m[k] for m in ms])) for k in ms[0]}, ms


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--method", required=True, choices=METHODS)
    ap.add_argument("--pen", type=float, default=1.0, help="Connected-vehicle fraction in [0, 1]")
    ap.add_argument("--demand", choices=("low", "med", "high"), default="med")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--episodes", type=int, default=200)
    ap.add_argument("--out", default="results")
    a = ap.parse_args()
    if not math.isfinite(a.pen) or not 0 <= a.pen <= 1:
        ap.error("--pen must be a finite fraction between 0 and 1 inclusive")
    if not 0 <= a.seed < 2**32:
        ap.error("--seed must be an integer between 0 and 4294967295 inclusive")
    if a.episodes < 1:
        ap.error("--episodes must be positive")
    os.makedirs(a.out, exist_ok=True)
    config = (a.method, a.pen, a.demand, a.seed, a.episodes)
    fn = Path(a.out) / run_name(*config[:4])
    if fn.exists():
        read_run(fn, *config)
        print("skip", fn)
        return

    # Aggregation and resume checks can read records without loading SUMO or Torch.
    import numpy as np
    import torch
    torch.set_num_threads(1)
    from simenv import IntersectionEnv
    from agents import A2C, DQN
    from baselines import run_fixed, run_mp
    t0 = time.time()
    kind, _, mode = a.method.partition("_")
    ITER = 3 if mode == "iter" else 1
    if mode == "iter": mode = "asym"
    obs_mode = "cv" if mode in ("cv", "asym") or a.method == "mp_cv" else "full"
    env = IntersectionEnv(demand=a.demand, pen=a.pen, obs_mode=obs_mode)
    curve = []
    if a.method == "fixed":
        res = [run_fixed(env, s) for s in TEST_SEEDS]
    elif kind == "mp":
        res = [run_mp(env, s) for s in TEST_SEEDS]
    else:
        torch.manual_seed(a.seed); np.random.seed(a.seed)
        ag = (A2C if kind == "a2c" else DQN)(mode, seed=a.seed)
        if kind == "dqn": ag.eps = 1.0
        for ep in range(a.episodes * ITER):
            rnd, e = divmod(ep, a.episodes)
            if e == 0 and rnd > 0: ag.reset_student()
            if kind == "dqn": ag.eps = max(0.05, (1.0 if rnd == 0 else 0.3) - e / (0.4 * a.episodes) * (1.0 if rnd == 0 else 0.25))
            o = env.reset(100000 + a.seed * 1000 + ep); done = False; R = 0
            full = env.last_full
            while not done:
                act = ag.act(o)
                o2, r, done, info = env.step(act)
                ag.store(o, full, act, r, done); o, full = o2, info["full_obs"]; R += r
                if kind == "dqn" and False: pass
            ag.update()
            if (ep + 1) % 20 == 0 or ep == 0:  # curve over all rounds
                m, _ = evaluate(env, ag, CURVE_SEEDS)
                curve.append({"ep": ep + 1, "train_return": R, **m})
        _, res = evaluate(env, ag, TEST_SEEDS)
    env.close()
    keys = res[0].keys()
    out = {"args": vars(a), "mean": {k: float(np.mean([m[k] for m in res])) for k in keys},
           "per_test_seed": res, "curve": curve, "wall_s": time.time() - t0}
    validate_run(out, *config)
    write_run(fn, out)
    print(fn, {k: round(v, 1) for k, v in out["mean"].items()}, f"{out['wall_s']:.0f}s")

if __name__ == "__main__":
    main()

"""Regenerate the one-second SUMO trajectories for the interactive viewer.

Run from the repository root with cvtsc-signal-control/requirements.txt installed.

    export SUMO_HOME=$(python -c 'import sumo; print(sumo.SUMO_HOME)')
    python docs/export_replays.py --workers 4

An optional --cache DIRECTORY saves and reuses the learned network weights.
Use a fresh directory when changing the model, seed or training environment.
The 27 policies are fresh training-seed-0 runs of the original 200-episode
trainer. CV and asymmetric models at 100% are additional viewer experiments.
Every trajectory uses traffic seed 1004. The archived report tables remain
separate and average across traffic seeds and training seeds.

Files are gzip-compressed UTF-8 JSON. frames[t] at seconds 0 through 1800
stores [phase, mean_wait_s, mean_travel_s, completed, stopped, pending,
entered, cars]. Phase codes 0/1/2/3 mean NS green/yellow then EW green/yellow.
The means use all entrants up to that second and truncate unfinished trips.
Stopped counts vehicles on incoming lanes. Pending counts SUMO insertion
requests still waiting. A car is four consecutive integers in the flat cars
array [id, front_x_decimetres, front_y_decimetres, clockwise_degrees_from_north].
Coordinates run east and north from the southwest corner of a 600 m square.
cv[id] is the smallest tested penetration percentage at which the vehicle is
connected. The full-information trajectories can therefore be recolored for
any tested penetration without changing their policies. endMetrics records
the actual end of the final 5- or 8-second decision, possibly after t=1800.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import os
import sys
import tempfile
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
CODE = HERE.parent / "cvtsc-signal-control"
sys.path.insert(0, str(CODE))
DEMANDS = ("med", "low", "high")
PENS = (30, 10, 50, 100)
TRAIN_SEED = 0
TEST_SEED = 1004


def train_jobs():
    for p in PENS:
        for d in DEMANDS:
            if p == PENS[0]:
                yield d, "dqn_full", 100
            for m in ("dqn_cv", "dqn_asym"):
                yield d, m, p


def stem(demand, method, pen):
    return f"{demand}_{method}_{pen}"


def train(job, work):
    """Run the original 200-episode trainer and retain its acting network."""
    import torch
    torch.set_num_threads(1)
    import run_experiment as runner
    d, m, p = job
    name = stem(*job)
    target = work / (name + ".pt")
    if target.exists():
        return
    original = runner.evaluate
    saved = []

    def evaluate(env, agent, seeds):
        scores = original(env, agent, seeds)
        if seeds == runner.TEST_SEEDS:
            saved.append(agent.q.state_dict())
        return scores

    print("Training", name, flush=True)
    with tempfile.TemporaryDirectory(dir=work) as out:
        argv = ["run_experiment.py", "--method", m, "--demand", d, "--pen", str(p/100),
                "--episodes", "200", "--seed", str(TRAIN_SEED), "--out", out]
        with patch.object(sys, "argv", argv), patch.object(runner, "evaluate", evaluate):
            runner.main()
        assert len(saved) == 1
        stage = Path(out) / target.name
        torch.save(saved[0], stage)
        stage.replace(target)
    print("Finished", name, flush=True)


def train_all(work, workers):
    import itertools
    work.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        list(pool.map(train, train_jobs(), itertools.repeat(work)))


def cv_thresholds(demand):
    """Generate the same identifiers and Bernoulli marks as the simulator."""
    from xml.etree import ElementTree
    from simenv import gen_routes
    thresholds, routes = [], []
    with tempfile.TemporaryDirectory() as folder:
        xml = Path(folder) / "routes.xml"
        for percent in sorted(PENS):
            gen_routes(xml, demand, percent / 100, TEST_SEED)
            vehicles = ElementTree.parse(xml).getroot().findall("vehicle")
            plan = [(v.get("id"), v.get("depart"), v.find("route").get("edges"))
                    for v in vehicles]
            if not routes:
                routes = plan
                thresholds = [100] * len(plan)
            elif routes != plan:
                raise ValueError("Route matching failed")
            for i, vehicle in enumerate(vehicles):
                if vehicle.get("id") != f"v{i}":
                    raise ValueError("Unexpected SUMO vehicle ID")
                if vehicle.get("type") == "cv":
                    thresholds[i] = min(thresholds[i], percent)
    return thresholds


def simulate(job, work):
    from simenv import IntersectionEnv, traci
    from baselines import run_fixed, run_mp

    demand, method, percent = job
    cv = cv_thresholds(demand)
    frames = [[0, 0, 0, 0, 0, 0, 0, []]]

    class Recorder(IntersectionEnv):
        travel_sum = 0

        def _advance(self, sec):
            # Preserve the original phase transitions and observe every
            # simulated second, including the initial step and yellow phases.
            reward = 0.0
            for _ in range(sec):
                self.travel_sum += len(self.depart) - len(self.arrive)
                reward += super()._advance(1)
                if self.t <= self.horizon:
                    self.capture()
            return reward / sec

        def capture(self):
            n = len(self.depart)
            phase = traci.trafficlight.getPhase("A0")
            cars = []
            for vid in traci.vehicle.getIDList():
                idx = int(vid[1:])
                x, y = traci.vehicle.getPosition(vid)
                angle = round(traci.vehicle.getAngle(vid)) % 360
                cars.extend((idx, round(x * 10), round(y * 10), angle))
                if (cv[idx] <= percent) != (vid in self.cv_ids):
                    raise ValueError(f"Connectivity mismatch for {vid}")
            if len(cars) // 4 != n - len(self.arrive):
                raise ValueError("Inconsistent number of active vehicles")
            frames.append([
                phase, round(self.halt_sum / max(1, n), 4),
                round(self.travel_sum / max(1, n), 4), len(self.arrive),
                self.queue_trace[-1], len(traci.simulation.getPendingVehicles()), n, cars
            ])

    cv_only = method in ("dqn_cv", "dqn_asym")
    env = Recorder(demand=demand, pen=percent / 100, obs_mode="cv" if cv_only else "full")
    try:
        if method == "fixed":
            result = run_fixed(env, TEST_SEED)
        elif method == "mp":
            result = run_mp(env, TEST_SEED)
        else:
            import torch
            torch.set_num_threads(1)
            from agents import DQN
            model = DQN(method.split("_")[1], seed=TRAIN_SEED)
            weights = torch.load(work / (stem(*job) + ".pt"), weights_only=True, map_location="cpu")
            model.q.load_state_dict(weights)
            obs = env.reset(TEST_SEED)
            done = False
            while not done:
                obs, _, done, _ = env.step(model.act(obs, greedy=True))
            result = env.metrics()
        if abs(result["avg_travel"] - env.travel_sum / len(env.depart)) > 1e-9:
            raise ValueError("Incremental travel time failed the terminal consistency check")
        if len(frames) != 1801 or result["generated"] != len(cv):
            raise ValueError("Incomplete replay")
    finally:
        env.close()
        Path(env.tmp).rmdir()
    return {"demand": demand, "method": method, "pen": percent, "seed": TEST_SEED,
            "trainingSeed": TRAIN_SEED if method.startswith("dqn_") else None,
            "generated": len(cv), "cv": cv, "frames": frames,
            "endSecond": env.t, "endMetrics": result}


def export(job, work):
    import gzip, json, math, zipfile
    from run_experiment import TEST_SEEDS, run_name
    d, m, p = job
    replay = simulate(job, work)
    if m in ("fixed", "mp"):
        with zipfile.ZipFile(CODE / "run_records.zip") as archive:
            record = json.loads(archive.read("results/" + run_name(m, 1.0, d, TRAIN_SEED)))
        expected = record["per_test_seed"][TEST_SEEDS.index(TEST_SEED)]
        for k, v in replay["endMetrics"].items():
            if not math.isclose(v, expected[k], abs_tol=1e-9):
                raise ValueError(f"Archived baseline mismatch: {job} {k} {v} vs {expected[k]}")
    payload = gzip.compress(json.dumps(replay, separators=(",", ":"), allow_nan=False).encode(),
                            compresslevel=8, mtime=0)
    dest = HERE / (stem(*job) + ".bin")
    with tempfile.TemporaryDirectory(dir=HERE) as directory:
        staged = Path(directory) / dest.name
        staged.write_bytes(payload)
        os.replace(staged, dest)
    print(f"{dest.name}: {len(payload)} bytes, terminal {replay['endSecond']} s, "
          f"{replay['endMetrics']['avg_wait']:.3f} s mean wait", flush=True)


def main():
    import itertools
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--cache", type=Path, help="Reuse or save policy weights in this directory.")
    parser.add_argument("--baselines-only", action="store_true")
    parser.add_argument("--export-only", action="store_true", help="Use existing cached weights.")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        work = args.cache or Path(tmp)
        jobs = [(d, m, 100) for d in DEMANDS for m in ("fixed", "mp")]
        if not args.baselines_only:
            if not args.export_only:
                train_all(work, args.workers)
            jobs += list(train_jobs())
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            list(pool.map(export, jobs, itertools.repeat(work)))


if __name__ == "__main__":
    main()

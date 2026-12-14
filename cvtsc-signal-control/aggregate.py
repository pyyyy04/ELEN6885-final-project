"""Validate a full experiment and rebuild its aggregate CSVs and diagnostic plots."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from run_experiment import METRICS, read_run, run_name
from verify_tables import design


def load_rows(directory):
    # Validate the complete design before replacing any existing analysis.
    expected = {}
    for (demand, method, pen), count in design().items():
        for seed in range(count):
            name = run_name(method, pen, demand, seed)
            expected[name] = (method, pen, demand, seed, 200)
    found = {p.name for p in directory.glob("*.json")}
    missing = sorted(expected.keys() - found)
    extra = sorted(found - expected.keys())
    if missing or extra:
        raise ValueError(
            f"{directory}: expected {len(expected)} runs. "
            f"Missing {len(missing)} {missing[:3]}, unexpected {len(extra)} {extra[:3]}."
        )

    rows = []
    generated = {}
    for name, config in expected.items():
        run = read_run(directory / name, *config)
        method, pen, demand, seed, _ = config
        counts = tuple(e["generated"] for e in run["per_test_seed"])
        if counts != generated.setdefault(demand, counts):
            raise ValueError(f"{name}: test demand differs from other {demand} runs")
        row = dict(method=method, pen=pen, demand=demand, seed=seed)
        row.update({metric: run["mean"][metric] for metric in METRICS})
        rows.append(row)
    return rows


def plots(df, directory):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    for dm in df.demand.unique():
        d = df[df.demand == dm]
        plt.figure(figsize=(4.2, 3))
        for m, label in [("dqn_cv", "DQN, CV-only"), ("dqn_asym", "DQN, CV + asymmetric")]:
            s = d[d.method == m].groupby("pen")["avg_wait"].agg(["mean", "std"])
            plt.errorbar(s.index * 100, s["mean"], s["std"], marker="o", capsize=3, label=label)
        for m, label, ls in [("dqn_full", "DQN, full obs", "-"),
                             ("mp", "Max-Pressure (full)", "--"), ("fixed", "Fixed-time", ":")]:
            s = d[d.method == m]["avg_wait"]
            plt.axhline(s.mean(), ls=ls, c="k", lw=1, label=label)
        plt.xlabel("CV penetration (%)")
        plt.ylabel("Avg waiting time (s)")
        plt.title(f"{dm} demand")
        plt.legend(fontsize=6)
        plt.tight_layout()
        plt.savefig(directory / f"wait_vs_pen_{dm}.pdf")
        plt.close()


def main():
    rows = load_rows(Path("results"))
    import pandas as pd
    df = pd.DataFrame(rows)
    metrics = ["avg_wait", "avg_queue", "avg_travel", "throughput"]
    grouped = df.groupby(["demand", "method", "pen"])[metrics].agg(["mean", "std", "count"])

    # Render everything first. Each destination is then replaced atomically.
    with TemporaryDirectory(dir=".") as tmp:
        stage = Path(tmp)
        (stage / "figs").mkdir()
        df.to_csv(stage / "all_runs.csv", index=False)
        grouped.to_csv(stage / "summary.csv")
        plots(df, stage / "figs")
        Path("figs").mkdir(exist_ok=True)
        for path in (stage / "figs").glob("*.pdf"):
            os.replace(path, Path("figs") / path.name)
        for name in ("summary.csv", "all_runs.csv"):
            os.replace(stage / name, name)
    print(grouped["avg_wait"].round(2).to_string())


if __name__ == "__main__":
    main()

"""Rebuild the five table bodies, both figures and all 42 DQN comparisons."""
import argparse
from pathlib import Path

import pandas as pd

import plot_curves
import verify_tests

FIGS = Path("figs")
DEMANDS = {"low": "Low", "med": "Medium", "high": "High"}
COLUMNS = [("fixed", 1.0), ("mp", 1.0), ("dqn_full", 1.0)]
COLUMNS += [(m, p) for p in (0.1, 0.3, 0.5) for m in ("dqn_cv", "dqn_asym")]


def figure_one(df):
    # The original Figure 1 layout, scales and Matplotlib settings.
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42})
    C = {"dqn_cv": "#D55E00", "dqn_asym": "#0072B2", "dqn_full": "#009E73", "mp": "#555555", "fixed": "#999999"}
    rows = DEMANDS
    # Fig 1: waiting time (top) and travel time (bottom) vs penetration
    fig, ax = plt.subplots(2, 3, figsize=(7.0, 3.6), sharex=True)
    for r, (met, yl) in enumerate([("avg_wait", "Avg. waiting time (s)"), ("avg_travel", "Avg. travel time (s)")]):
        for a_, dm in zip(ax[r], ["low", "med", "high"]):
            d = df[df.demand == dm]
            for m, lab in [("dqn_cv", "DQN, CV-only"), ("dqn_asym", "DQN, CV + asym. teacher")]:
                s_ = d[d.method == m].groupby("pen")[met].agg(["mean", "std"])
                a_.errorbar(s_.index * 100, s_["mean"], s_["std"], marker="o", ms=3, capsize=2, lw=1, color=C[m], label=lab)
            for m, lab, ls in [("dqn_full", "DQN, all vehicles", "-"), ("mp", "Max-Pressure (all vehicles)", "--")]:
                a_.axhline(d[d.method == m][met].mean(), ls=ls, color=C[m], lw=1, label=lab)
            if r == 0: a_.set_title(f"{rows[dm]} demand")
            if r == 1: a_.set_xlabel("CV penetration (%)"); a_.set_xticks([10, 30, 50])
        ax[r][0].set_ylabel(yl)
    h, l = ax[0][0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=4, frameon=False, fontsize=6.5)
    fig.tight_layout(rect=(0, 0.06, 1, 1)); fig.savefig("figs/fig_wait_vs_pen.pdf"); plt.close()


def tables(df):
    df = df.assign(notins=df.generated - df.departed)
    groups = df.groupby(["demand", "method", "pen"])
    summary = groups[["avg_wait", "avg_travel", "throughput", "notins", "generated"]]
    summary.agg(["mean", "std", "count"]).to_csv(FIGS / "summary_by_method.csv")

    def cell(demand, method, p, metric, decimals=1):
        x = groups.get_group((demand, method, p))[metric]
        value = f"{x.mean():.{decimals}f}"
        if len(x) > 1:
            value += r"\,$\pm$\," + f"{x.std(ddof=1):.{decimals}f}"
        return value

    def save(name, rows):
        lines = [" & ".join(row) + r" \\" for row in rows]
        (FIGS / f"table_{name}.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")

    for metric, name in [("avg_wait", "main"), ("avg_travel", "travel"),
                         ("throughput", "thr"), ("notins", "notins")]:
        save(name, [[title] + [cell(d, m, p, metric) for m, p in COLUMNS]
                    for d, title in DEMANDS.items()])

    labels = {"mp": "Max-Pressure", "fixed": "Fixed-time", "dqn_full": "DQN-full",
              "dqn_cv": "DQN-CV", "dqn_asym": r"Asym.\ DQN"}
    high = []
    for m, p in [COLUMNS[1], COLUMNS[0], *COLUMNS[2:]]:
        suffix = rf", $p={p * 100:.0f}\%$" if p < 1 else ""
        high.append([labels[m] + suffix, cell("high", m, p, "notins"),
                     cell("high", m, p, "throughput", 0)])
    save("high", high)


def tests():
    # Holm uses the full values before any formatting for the paper.
    rows = pd.DataFrame(verify_tests.run("all_runs.csv", "test_results.csv"))
    # Preserve upstream file names and column names for extra_stats.py.
    rows = rows.rename(columns={"welch_p": "p", "welch_p_holm": "p_holm",
                                "difference_s": "asym_minus_cv", "reference": "ref",
                                "mean_s": "iter_mean", "reference_mean_s": "ref_mean"})
    keys = ["demand", "pen", "metric"]
    main = rows.loc[rows.family == "asym_vs_cv", keys + ["asym_minus_cv", "p"]]
    it = rows.loc[rows.family == "iter", keys + ["ref", "iter_mean", "ref_mean", "p"]]
    main.to_csv(FIGS / "asym_vs_cv_tests.csv", index=False)
    it.to_csv(FIGS / "iter_tests.csv", index=False)
    cols = keys + ["asym_minus_cv", "p", "family", "p_holm", "ref", "iter_mean", "ref_mean"]
    rows.loc[rows.family == "asym_vs_cv", ["ref", "iter_mean", "ref_mean"]] = None
    rows.loc[rows.family == "iter", "asym_minus_cv"] = None
    rows[cols].to_csv(FIGS / "holm_tests.csv", index=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keep-figure-1", action="store_true",
                        help="Keep the bundled Figure 1 PDF and skip Matplotlib.")
    parser.add_argument("--results", type=Path,
                        help="Refresh curves.csv from the given upstream JSON directory.")
    args = parser.parse_args()
    FIGS.mkdir(exist_ok=True)
    df = pd.read_csv("all_runs.csv", float_precision="round_trip")
    if len(df) != 320 or df.duplicated(["method", "demand", "pen", "seed"]).any():
        raise ValueError("Expected 320 distinct runs. Check all_runs.csv.")
    tests()
    tables(df)
    if args.results:
        plot_curves.refresh(args.results)
    plot_curves.render(FIGS / "fig_curves.pdf")
    if not args.keep_figure_1:
        figure_one(df)


if __name__ == "__main__":
    main()

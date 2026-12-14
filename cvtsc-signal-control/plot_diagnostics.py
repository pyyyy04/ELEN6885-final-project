"""Plot the separate diagnostic sample. Reads the saved CSV without training."""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from diagnostics import METHODS, summarize

LABELS = ["CV-only DQN", "Asymmetric DQN", "CV-only A2C"]
COLORS = ["#1469aa", "#bb5219", "#168068"]


def plot(folder):
    summarize(folder)
    data = pd.read_csv(folder / "diagnostic_traces.csv")
    data = data[data.learning_rate == 0.001]
    fig, axes = plt.subplots(3, 3, figsize=(11, 7.8), sharex=True)
    for col, (method, label, color) in enumerate(zip(METHODS, LABELS, COLORS)):
        group = data[data.method == method]
        axes[0, col].set_title(label, weight="bold", loc="left", fontsize=12, color=color)
        for row, (field, title) in enumerate([
            ("train_return", "Episode return"),
            ("loss", "Training loss"),
            ("entropy_nats", "Action entropy (nats)"),
        ]):
            ax = axes[row, col]
            series = group.pivot(index="episode", columns="seed", values=field)
            for seed in series:
                ax.plot(series.index, series[seed], lw=0.65, color=color, alpha=0.25)
            smooth = series.mean(axis=1).rolling(10, min_periods=1).mean()
            ax.plot(series.index, smooth, lw=1.7, color=color)
            ax.spines[["top", "right"]].set_visible(False)
            ax.grid(axis="y", alpha=0.25)
            ax.set_xticks([1, 50, 100, 150, 200])
            ax.set_xlim(1, 200)
            ax.tick_params(labelsize=9)
            if field == "loss" and series.min().min() > 0:
                ax.set_yscale("log")
            if field == "entropy_nats":
                ax.set_ylim(0, 0.74)
                ax.set_xlabel("Training episode")
            if col == 0:
                ax.set_ylabel(title)
    fig.subplots_adjust(left=0.085, right=0.975, bottom=0.14, top=0.835, hspace=0.2, wspace=0.25)
    fig.text(0.06, 0.94, "Training at 10% penetration and medium demand", fontsize=17, weight="bold")
    fig.text(0.06, 0.9, "Independent reruns  /  Learning rate 0.001  /  Three training seeds per controller", fontsize=10)
    fig.text(0.06, 0.057, "Thin lines show individual runs. The heavy line shows a trailing 10-episode mean across seeds. DQN loss begins after replay warm-up.", fontsize=9)
    fig.text(0.06, 0.033, "Loss scales differ by objective. DQN action entropy follows the exploration schedule. A2C entropy comes from the learned policy.", fontsize=9)
    out = folder / "figs"
    out.mkdir(exist_ok=True)
    fig.savefig(out / "training_diagnostics.pdf", metadata={"CreationDate": None})
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=Path("."))
    plot(parser.parse_args().folder)

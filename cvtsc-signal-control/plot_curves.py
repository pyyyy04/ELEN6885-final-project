"""Rebuild Figure 2 from curves.csv using Python 3 and ReportLab.

Run 'python plot_curves.py' to render fig_curves.pdf. To refresh curves.csv
first, pass the path to cvtsc-signal-control/results as the sole argument.
Each measurement is one trained policy's mean waiting time (seconds) on
the three curve seeds at that training episode. The plotted bands use
the sample standard deviation over the ten training seeds.
"""

import argparse
import csv
import json
from pathlib import Path
from statistics import mean, stdev

from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

HERE = Path(__file__).resolve().parent
DATA = HERE / "curves.csv"
EPISODES = tuple(range(20, 201, 20))
DEMANDS = {"med": "Medium demand", "high": "High demand"}
# Method, penetration, legend text, color, dash pattern
SERIES = (
    ("dqn_full", 1.0, "DQN-full", "#009E73", ()),
    ("dqn_cv", 0.1, "CV-only (10%)", "#D55E00", (3, 1.6)),
    ("dqn_asym", 0.1, "Asymmetric (10%)", "#0072B2", ()),
)
WIDTH, HEIGHT = 235, 155
BOTTOM, TOP, YMAX = 38, 141, 110
INK = "#1B242C"


def refresh(results):
    """Extract the ten checkpoints for each controller, demand and seed."""
    rows = []
    for demand in DEMANDS:
        for method, p, _, _, _ in SERIES:
            for seed in range(10):
                path = results / f"{method}_p{p:g}_{demand}_s{seed}.json"
                curve = json.loads(path.read_text(encoding="utf-8"))["curve"]
                wait = {r["ep"]: r["avg_wait"] for r in curve}
                rows.append([demand, method, p, seed, *(wait[t] for t in EPISODES)])
    with DATA.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["demand", "method", "pen", "seed", *EPISODES])
        writer.writerows(rows)


def read_data():
    with DATA.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    curves = {}
    for demand in DEMANDS:
        for method, p, _, _, _ in SERIES:
            group = [r for r in rows if r["demand"] == demand
                     and r["method"] == method and float(r["pen"]) == p]
            if sorted(int(r["seed"]) for r in group) != list(range(10)):
                raise ValueError(f"Expected seeds 0 to 9 for {method}, {demand}")
            curve = []
            for t in EPISODES:
                values = [float(r[str(t)]) for r in group]
                mu, sd = mean(values), stdev(values)
                if not 0 <= mu - sd <= mu + sd <= YMAX:
                    raise ValueError("Extend the y-axis to show the full SD bands.")
                curve.append((t, mu, sd))
            curves[demand, method] = curve
    return curves


def label(pdf, x, y, text, size=7.5, bold=False, align="center"):
    pdf.setFillColor(HexColor(INK))
    pdf.setFont("VeraBold" if bold else "Vera", size)
    draw = {"center": pdf.drawCentredString, "left": pdf.drawString,
            "right": pdf.drawRightString}
    draw[align](x, y, str(text))


def path(pdf, points, fill=None, dash=(), stroke=None):
    pdf.saveState()
    line = pdf.beginPath()
    line.moveTo(*points[0])
    for point in points[1:]:
        line.lineTo(*point)
    if fill:
        line.close()
        pdf.setFillColor(HexColor(fill))
        pdf.setFillAlpha(0.17)
        pdf.drawPath(line, stroke=0, fill=1)
    else:
        pdf.setStrokeColor(HexColor(stroke))
        pdf.setLineWidth(1.05)
        pdf.setLineJoin(1)
        pdf.setLineCap(1)
        pdf.setDash(list(dash))
        pdf.drawPath(line)
    pdf.restoreState()


def panel(pdf, curves, demand, left):
    right = left + 92

    def x(t):
        return left + 2.5 + (t - 20) * (right - left - 5) / 180

    def y(wait):
        return BOTTOM + wait * (TOP - BOTTOM) / YMAX

    label(pdf, (left + right) / 2, 147, DEMANDS[demand], 8.5, bold=True)
    for wait in range(0, YMAX, 20):
        pdf.setLineWidth(0.35)
        pdf.setStrokeColor(HexColor("#D2D9DD"))
        pdf.line(left, y(wait), right, y(wait))
        if demand == "med":
            label(pdf, left - 4, y(wait) - 2.4, wait, 7, align="right")
    pdf.setLineWidth(0.55)
    pdf.setStrokeColor(HexColor(INK))
    pdf.line(left, BOTTOM, left, TOP)
    pdf.line(left, BOTTOM, right, BOTTOM)
    for t in EPISODES:
        major = t in (20, 80, 140, 200)
        pdf.line(x(t), BOTTOM, x(t), BOTTOM - (2.5 if major else 1.3))
        if major:
            label(pdf, x(t), BOTTOM - 10, t, 7)

    for method, _, _, color, _ in SERIES:
        points = curves[demand, method]
        upper = [(x(t), y(mu + sd)) for t, mu, sd in points]
        lower = [(x(t), y(mu - sd)) for t, mu, sd in reversed(points)]
        path(pdf, upper + lower, fill=color)
    # Draw the dashed CV-only line last so both means show where they coincide.
    for method, _, _, color, dash in (SERIES[0], SERIES[2], SERIES[1]):
        points = [(x(t), y(mu)) for t, mu, _ in curves[demand, method]]
        path(pdf, points, stroke=color, dash=dash)


def render(output=HERE / "fig_curves.pdf"):
    curves = read_data()
    pdfmetrics.registerFont(TTFont("Vera", "Vera.ttf"))
    pdfmetrics.registerFont(TTFont("VeraBold", "VeraBd.ttf"))
    pdf = Canvas(str(output), pagesize=(WIDTH, HEIGHT),
                 pageCompression=1, invariant=1)
    pdf.setTitle("Waiting time during training at 10% CV penetration")
    pdf.setAuthor("ELEN E6885 Final Project")
    panel(pdf, curves, "med", 28)
    panel(pdf, curves, "high", 136)
    pdf.saveState()
    pdf.translate(7, (BOTTOM + TOP) / 2)
    pdf.rotate(90)
    label(pdf, 0, 0, "Avg. waiting time (s)", 8)
    pdf.restoreState()
    label(pdf, 128, 16.5, "Training episode", 8)
    for left, (_, _, text, color, dash) in zip((6, 67, 143), SERIES):
        path(pdf, [(left, 5), (left + 12, 5)], stroke=color, dash=dash)
        label(pdf, left + 16, 2.5, text, 7.2, align="left")
    pdf.showPage()
    pdf.save()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path, nargs="?")
    args = parser.parse_args()
    if args.results:
        refresh(args.results)
    render()

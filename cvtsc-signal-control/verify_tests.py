"""Recheck two-sided DQN comparisons from the repository's all_runs.csv.

Run with Python 3.9+ (standard library only):
    python3 verify_tests.py [all_runs.csv] [test_results.csv]

Each observation is one training run's average over the ten test seeds.
The sensitivity analysis pairs runs by training seed. Holm adjustment is
separate for each family and each analysis, using unrounded p-values.
"""
import argparse
import csv
import math
from itertools import product
from statistics import mean, variance


def two_sided_p(t, df):
    """Student t tail via x = sqrt(df) * cot(theta) and Simpson quadrature."""
    n = 4096
    step = math.atan2(math.sqrt(df), abs(t)) / n
    scale = 2 * math.gamma((df + 1) / 2) / (math.sqrt(math.pi) * math.gamma(df / 2))
    # In this experiment df >= 9, so the integrand is zero at theta = 0.
    terms = ((1 if i == n else 4 if i % 2 else 2) * math.sin(i * step) ** (df - 1)
             for i in range(1, n + 1))
    return min(1.0, scale * step * math.fsum(terms) / 3)


def compare(a, b):
    n = len(a)
    diff = [x - y for x, y in zip(a, b)]
    delta = mean(diff)
    va, vb = variance(a) / n, variance(b) / n
    df = (va + vb) ** 2 * (n - 1) / (va ** 2 + vb ** 2)
    welch = delta / math.sqrt(va + vb)
    paired = delta / math.sqrt(variance(diff) / n)
    return dict(n_per_method=n, mean_s=mean(a), reference_mean_s=mean(b),
                difference_s=delta, welch_p=two_sided_p(welch, df),
                paired_p=two_sided_p(paired, n - 1))


def holm(rows, key):
    adjusted = 0.0
    for i, row in enumerate(sorted(rows, key=lambda r: r[key])):
        adjusted = max(adjusted, min(1.0, (len(rows) - i) * row[key]))
        row[key + "_holm"] = adjusted


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", nargs="?", default="all_runs.csv")
    parser.add_argument("output", nargs="?", default="test_results.csv")
    args = parser.parse_args()
    run(args.source, args.output)


def run(source, output):
    data = {}
    with open(source, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            key = row["demand"], float(row["pen"]), row["method"], int(row["seed"])
            if key in data:
                raise ValueError(f"Duplicate run {key}")
            data[key] = row

    families = [
        ("asym_vs_cv", "dqn_asym", ["low", "med", "high"], ["dqn_cv"]),
        ("iter", "dqn_iter", ["med", "high"], ["dqn_cv", "dqn_asym"]),
    ]
    results = []
    for family, method, demands, references in families:
        rows = []
        for d, p, metric, ref in product(demands, [0.1, 0.3, 0.5],
                                         ["avg_wait", "avg_travel"], references):
            # Require all ten training seed IDs in both methods, in the same order.
            a, b = [[float(data[d, p, m, seed][metric]) for seed in range(10)]
                    for m in (method, ref)]
            rows.append(dict(family=family, demand=d, pen=p, metric=metric,
                             method=method, reference=ref, **compare(a, b)))
        for key in ("welch_p", "paired_p"):
            holm(rows, key)
            minimum = min(r[key + "_holm"] for r in rows)
            print(f"{family} ({len(rows)} tests)  minimum {key}_holm = {minimum:.6f}")
        results.extend(rows)
    with open(output, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)
    return results


if __name__ == "__main__":
    main()

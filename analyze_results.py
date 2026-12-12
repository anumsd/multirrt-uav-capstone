"""Summarise the runs saved by run_experiments.py.

Run from the repo root:   python analyze_results.py

- Recomputes F_L and F_S from the saved paths with the same rules as the released
  analys_length.py / analys_smooth.py (F_S skips zero-length segments and |cos| > 1).
- F_T is the time stored by the runner (search, plus node reduction and Bezier for MultiRRT).
- Statistics use successful runs only; the success rate counts every attempted seed.
- Compares with the paper using MEANS: the paper's own plotting code (original_code/analys_*.py)
  draws the mean as the central line, a box of mean +/- 0.52 std, and whiskers at min and max.
- Writes results/summary.csv, results/figures/scen<N>_boxplots.png (median and quartiles)
  and results/figures/scen<N>_paperstyle.png (drawn with the paper's rule).
"""
import csv
import glob
import math
import os
import pickle

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import stats as sps

HERE = os.path.dirname(os.path.abspath(__file__))
METHODS = ["rrtstar", "rrtsmart", "multirrt", "multirrt_a75"]
LABELS = {"rrtstar": "RRT*", "rrtsmart": "RRT*-Smart", "multirrt": "MultiRRT 60", "multirrt_a75": "MultiRRT 75"}

# Approximate values read by eye from the paper's Figs 13 to 15: (F_L m, F_S, F_T s)
PAPER = {1: {"rrtstar": (1330, 0.67, 3.0), "rrtsmart": (1160, 0.85, 38.0), "multirrt": (1150, 0.13, 1.0)},
         2: {"rrtstar": (1290, 0.67, 3.5), "rrtsmart": (1110, 0.76, 39.0), "multirrt": (1050, 0.10, 0.5)}}


def f_length(paths):
    out = []
    for p in paths:
        out.append(sum(math.hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(p[:-1], p[1:])))
    return float(np.mean(out))


def f_smooth(paths):
    vals = []
    for p in paths:
        total, used = 0.0, 0
        for i in range(1, len(p) - 1):
            v1 = (p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1])
            v2 = (p[i + 1][0] - p[i][0], p[i + 1][1] - p[i][1])
            m1, m2 = math.hypot(*v1), math.hypot(*v2)
            if m1 == 0 or m2 == 0:
                continue
            c = (v1[0] * v2[0] + v1[1] * v2[1]) / (m1 * m2)
            if abs(c) > 1:
                continue
            total += math.acos(c)
            used += 1
        if used:
            vals.append(total / used)
    return float(np.mean(vals)) if vals else float("nan")


def load(scen, method):
    """Return (attempted, list of (F_L, F_S, F_T) for successful runs)."""
    pattern = os.path.join(HERE, "results", "paths", "scen%d_%s_seed*.pkl" % (scen, method))
    attempted, ok = 0, []
    for f in sorted(glob.glob(pattern)):
        with open(f, "rb") as fh:
            d = pickle.load(fh)
        attempted += 1
        if d["row"]["status"] != "ok":
            continue
        paths = d.get("paths_final") or d["paths_raw"]
        ok.append((f_length(paths), f_smooth(paths), float(d["row"]["F_T"])))
    return attempted, ok


def stats(values):
    a = np.array(values, dtype=float)
    a = a[~np.isnan(a)]
    if len(a) == 0:
        return float("nan"), float("nan"), float("nan")
    return float(np.median(a)), float(np.mean(a)), float(np.std(a))


def paper_style_boxes(groups):
    """Boxes drawn the way the released analys_*.py does: line = mean,
    box = mean +/- 0.52 std (30th to 70th percentile of a fitted normal), whiskers = min and max."""
    out = []
    for g in groups:
        a = np.array(g, dtype=float)
        a = a[~np.isnan(a)]
        if len(a) == 0:
            print("warning: empty group in paper-style plot")
            a = np.array([0.0])
        m, sd = a.mean(), a.std()
        out.append(dict(med=m, q1=m + sd * sps.norm.ppf(0.3), q3=m + sd * sps.norm.ppf(0.7),
                        whislo=a.min(), whishi=a.max()))
    return out


def main():
    summary, data = [], {}
    for scen in (1, 2, 3, 4):
        for m in METHODS:
            attempted, ok = load(scen, m)
            if attempted == 0:
                continue
            data[(scen, m)] = ok
            row = {"scenario": scen, "method": m, "attempted": attempted, "successes": len(ok),
                   "success_rate": round(len(ok) / attempted, 3)}
            for k, name in enumerate(["F_L", "F_S", "F_T"]):
                med, mean, std = stats([r[k] for r in ok])
                row[name + "_median"], row[name + "_mean"], row[name + "_std"] = med, mean, std
            summary.append(row)

    if not summary:
        print("No runs found in results/paths/.")
        return

    print("%-4s %-14s %-9s %-24s %-22s %-22s" % ("scen", "method", "ok/n", "F_L median (mean±std)",
                                                "F_S median (mean±std)", "F_T median (mean±std)"))
    for r in summary:
        print("%-4d %-14s %-9s %-24s %-22s %-22s" % (
            r["scenario"], LABELS[r["method"]], "%d/%d" % (r["successes"], r["attempted"]),
            "%.0f (%.0f±%.0f)" % (r["F_L_median"], r["F_L_mean"], r["F_L_std"]),
            "%.3f (%.3f±%.3f)" % (r["F_S_median"], r["F_S_mean"], r["F_S_std"]),
            "%.1f (%.1f±%.1f)" % (r["F_T_median"], r["F_T_mean"], r["F_T_std"])))

    print("\nRatios of my MEANS to MultiRRT 60 (the paper's plot line is the mean; paper values read by eye in brackets, where entered):")
    for scen in (1, 2, 3, 4):
        mine = {r["method"]: r for r in summary if r["scenario"] == scen}
        if "multirrt" not in mine:
            continue
        for base in ("rrtstar", "rrtsmart"):
            if base not in mine:
                continue
            ref = mine["multirrt"]
            pb, pm = PAPER.get(scen, {}).get(base), PAPER.get(scen, {}).get("multirrt")
            line = "scen %d, %-10s F_S x%.1f   F_L x%.2f   F_T x%.1f" % (
                scen, LABELS[base],
                mine[base]["F_S_mean"] / ref["F_S_mean"],
                mine[base]["F_L_mean"] / ref["F_L_mean"],
                mine[base]["F_T_mean"] / ref["F_T_mean"])
            if pb and pm:
                line += "   [paper: F_S x%.1f, F_L x%.2f, F_T x%.1f]" % (pb[1] / pm[1], pb[0] / pm[0], pb[2] / pm[2])
            print(line)

    os.makedirs(os.path.join(HERE, "results", "figures"), exist_ok=True)
    with open(os.path.join(HERE, "results", "summary.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0].keys()))
        w.writeheader()
        w.writerows(summary)

    for scen in (1, 2, 3, 4):
        present = [m for m in METHODS if (scen, m) in data and data[(scen, m)]]
        if not present:
            continue
        fig, axes = plt.subplots(1, 3, figsize=(13, 4))
        for k, (ax, title) in enumerate(zip(axes, ["Path length F_L [m]", "Smooth score F_S [rad]", "Computation time F_T [s]"])):
            ax.boxplot([[r[k] for r in data[(scen, m)]] for m in present])
            ax.set_xticks(range(1, len(present) + 1))
            ax.set_xticklabels(["%s\n(n=%d)" % (LABELS[m], len(data[(scen, m)])) for m in present], fontsize=8)
            ax.set_title(title)
            if k == 2:
                ax.set_yscale("log")  # RRT*-Smart is ~100x slower than MultiRRT
        fig.suptitle("Scenario %d (successful runs only)" % scen)
        fig.tight_layout()
        fig.savefig(os.path.join(HERE, "results", "figures", "scen%d_boxplots.png" % scen), dpi=150)
        plt.close(fig)
    for scen in (1, 2, 3, 4):
        present = [m for m in METHODS if (scen, m) in data and data[(scen, m)]]
        if not present:
            continue
        fig, axes = plt.subplots(1, 3, figsize=(13, 4))
        for k, (ax, title) in enumerate(zip(axes, ["Path length F_L [m]", "Smooth score F_S [rad]", "Computation time F_T [s]"])):
            ax.bxp(paper_style_boxes([[r[k] for r in data[(scen, m)]] for m in present]), showfliers=False)
            ax.set_xticklabels(["%s\n(n=%d)" % (LABELS[m], len(data[(scen, m)])) for m in present], fontsize=8)
            ax.set_title(title)
            ax.grid(axis="y")
        fig.suptitle("Scenario %d, paper's plotting rule: line = mean, box = mean +/- 0.52 std, whiskers = min/max" % scen, fontsize=10)
        fig.tight_layout()
        fig.savefig(os.path.join(HERE, "results", "figures", "scen%d_paperstyle.png" % scen), dpi=150)
        plt.close(fig)
    print("\nSaved results/summary.csv and results/figures/")


if __name__ == "__main__":
    main()

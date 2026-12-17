"""Summarise the corridor experiment (turning angle by passage width).

Run from the repo root after run_experiments.py has produced results/raw/corridor_*.csv:
    python analyze_extension.py                # uses seeds >= 100 (the final grid)
    python analyze_extension.py --min-seed 0   # use every seed (e.g. to look at the pilot)
    python analyze_extension.py --iters 20000       # the runs made with --max-iter 20000 (search-budget test)
    python analyze_extension.py --min-clearance 0   # stricter: a run only counts as a success if its
                                                    # path never enters an obstacle (needs check_paths.py first)

For every (angle, gap width): runs attempted, successes, success rate with a 95% Wilson
interval, and the median F_L (path length) and F_S (mean turning angle, rad) over the
successful runs only. RRT* (no turning limit) is the reference for each width.
Writes results/extension_summary.csv and results/figures/extension_*.png.
"""
import argparse
import csv
import glob
import math
import os
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import corridor_map

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "results", "raw")


def wilson(k, n, z=1.96):
    if n == 0:
        return float("nan"), float("nan")
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def num(v):
    return float(v) if v not in ("", None) else float("nan")


def read(path, min_seed):
    with open(path, newline="") as f:
        return [r for r in csv.DictReader(f) if int(r["seed"]) >= min_seed]


CLEAR = {}      # (group, seed) -> clearance of the reported path, from results/path_clearance.csv
MIN_CLEAR = None


def passes(group, r):
    if MIN_CLEAR is None:
        return True
    c = CLEAR.get((group, int(r["seed"])))
    return c is not None and c >= MIN_CLEAR


def cell(rows, group=None):
    ok = [r for r in rows if r["status"] == "ok" and passes(group, r)]
    n, k = len(rows), len(ok)
    lo, hi = wilson(k, n)
    med = lambda col: float(np.median([num(r[col]) for r in ok])) if ok else float("nan")
    return dict(n=n, k=k, rate=(k / n if n else float("nan")), lo=lo, hi=hi,
                F_L=med("F_L"), F_S=med("F_S"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-seed", type=int, default=100)
    ap.add_argument("--iters", type=int, default=None,
                    help="read the runs made with --max-iter N instead of the default 5000-iteration runs")
    ap.add_argument("--min-clearance", type=float, default=None,
                    help="count a run as a success only if its path stays at least this far from every obstacle")
    args = ap.parse_args()
    global MIN_CLEAR
    MIN_CLEAR = args.min_clearance
    isuf = "" if args.iters is None else "_i%d" % args.iters
    suffix = ("" if MIN_CLEAR is None else "_clear%g" % MIN_CLEAR) + isuf
    if MIN_CLEAR is not None:
        with open(os.path.join(HERE, "results", "path_clearance.csv"), newline="") as f:
            for r in csv.DictReader(f):
                CLEAR[(r["group"], int(r["seed"]))] = float(r["min_clearance"])
        print("Success here also requires path clearance >= %g (obstacle edge distance, from check_paths.py)." % MIN_CLEAR)

    multi, ref = {}, {}
    for p in glob.glob(os.path.join(RAW, "corridor_w*_multirrt_a*.csv")):
        m = re.search(r"corridor_w([0-9.]+)_multirrt_a([0-9.]+)%s\.csv$" % isuf, p)
        if not m:
            continue
        multi[(float(m.group(2)), float(m.group(1)))] = cell(read(p, args.min_seed), os.path.basename(p)[:-4])
    for p in glob.glob(os.path.join(RAW, "corridor_w*_rrtstar.csv")):
        m = re.search(r"corridor_w([0-9.]+)_rrtstar\.csv$", p)
        ref[float(m.group(1))] = cell(read(p, args.min_seed), os.path.basename(p)[:-4])
    multi = {k: v for k, v in multi.items() if v["n"]}
    ref = {k: v for k, v in ref.items() if v["n"]}
    if not multi:
        print("No corridor results found (seeds >= %d)." % args.min_seed)
        return

    angles = sorted({a for a, _ in multi})
    widths = sorted({w for _, w in multi})

    def grid(title, fmt):
        print("\n" + title)
        cells = {(a, w): (fmt(multi[(a, w)]) if (a, w) in multi else "-") for a in angles for w in widths}
        colw = max([len("%g" % w) for w in widths] + [len(v) for v in cells.values()]) + 3
        print("%-8s" % "angle" + "".join(("%g" % w).rjust(colw) for w in widths))
        for a in angles:
            print(("%g" % a).ljust(8) + "".join(cells[(a, w)].rjust(colw) for w in widths))

    grid("Success: successes/attempts (rows = max turning angle in degrees, columns = gap width)",
         lambda c: "%d/%d" % (c["k"], c["n"]))
    grid("Success rate with 95% interval", lambda c: "%.2f (%.2f-%.2f)" % (c["rate"], c["lo"], c["hi"]))
    grid("Median F_L [m] over successful runs", lambda c: "%.0f" % c["F_L"] if c["k"] else "-")
    grid("Median F_S [rad] over successful runs", lambda c: "%.3f" % c["F_S"] if c["k"] else "-")
    print("\nRRT* reference (no turning limit): successes/attempts, median F_L, median F_S")
    for w in widths:
        if w in ref:
            c = ref[w]
            print("width %-6g %d/%d   F_L=%s   F_S=%s" % (
                w, c["k"], c["n"], "%.0f" % c["F_L"] if c["k"] else "-", "%.3f" % c["F_S"] if c["k"] else "-"))

    bound = {w: corridor_map.shortest_length(corridor_map.corridor_config(w)) for w in widths}
    print("\nShortest possible F_L [m] (collision-free, no turning limit): " +
          "   ".join("width %g: %.0f" % (w, bound[w]) for w in widths))

    os.makedirs(os.path.join(HERE, "results", "figures"), exist_ok=True)
    with open(os.path.join(HERE, "results", "extension_summary%s.csv" % suffix), "w", newline="") as f:
        w_ = csv.writer(f)
        w_.writerow(["method", "angle_deg", "gap_width", "attempts", "successes", "success_rate",
                     "ci_low", "ci_high", "median_F_L", "median_F_S"])
        for (a, w), c in sorted(multi.items()):
            w_.writerow(["multirrt", a, w, c["n"], c["k"], c["rate"], c["lo"], c["hi"], c["F_L"], c["F_S"]])
        for w, c in sorted(ref.items()):
            w_.writerow(["rrtstar", "", w, c["n"], c["k"], c["rate"], c["lo"], c["hi"], c["F_L"], c["F_S"]])

    # figure 1: success rate against width, one line per angle
    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    for a in angles:
        ws = [w for w in widths if (a, w) in multi]
        r = np.array([multi[(a, w)]["rate"] for w in ws])
        lo = np.array([multi[(a, w)]["lo"] for w in ws])
        hi = np.array([multi[(a, w)]["hi"] for w in ws])
        ax.errorbar(ws, r, yerr=[r - lo, hi - r], marker="o", capsize=3, label="%g deg" % a)
    ax.set_xlabel("gap width"); ax.set_ylabel("success rate"); ax.set_ylim(-0.03, 1.03)
    ax.set_title("MultiRRT success rate (95% Wilson intervals)", fontsize=10)
    ax.legend(title="max turning angle", loc="center left", bbox_to_anchor=(1.02, 0.5)); ax.grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(os.path.join(HERE, "results", "figures", "extension_success%s.png" % suffix), dpi=150, bbox_inches="tight")
    plt.close(fig)

    # figure 2: median F_L and F_S for the successful runs, with RRT* as reference
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.4))
    empty = [a for a in angles if not any(multi[(a, w)]["k"] for w in widths if (a, w) in multi)]
    for ax, col, label in zip(axes, ["F_L", "F_S"], ["median path length F_L [m]", "median smooth score F_S [rad]"]):
        for a in angles:
            ws = [w for w in widths if (a, w) in multi and multi[(a, w)]["k"]]
            if not ws:
                continue
            line, = ax.plot(ws, [multi[(a, w)][col] for w in ws], marker="o", label="MultiRRT %g deg" % a)
            few = [w for w in ws if multi[(a, w)]["k"] < 10]
            if few:
                ax.plot(few, [multi[(a, w)][col] for w in few], "o", markerfacecolor="white",
                        markeredgecolor=line.get_color(), markersize=8, linestyle="none", zorder=3)
        wr = [w for w in widths if w in ref and ref[w]["k"]]
        if wr:
            ax.plot(wr, [ref[w][col] for w in wr], "k--", marker="s", label="RRT* (reference)")
        if col == "F_L":
            ax.plot(widths, [bound[w] for w in widths], ":", color="gray", marker="^", label="shortest possible (no turning limit)")
        ax.plot([], [], "o", markerfacecolor="white", markeredgecolor="gray", linestyle="none", label="hollow: fewer than 10 successes")
        ax.set_xlabel("gap width"); ax.set_ylabel(label); ax.grid(alpha=0.3)
    axes[0].legend(fontsize=8)
    note = "Successful runs only; cells with no success are left out"
    if empty:
        note += " (no successes at %s deg)" % ", ".join("%g" % a for a in empty)
    fig.suptitle(note, fontsize=10)
    fig.tight_layout(); fig.savefig(os.path.join(HERE, "results", "figures", "extension_metrics%s.png" % suffix), dpi=150)
    plt.close(fig)
    print("\nSaved results/extension_summary%s.csv and results/figures/extension_success%s.png, extension_metrics%s.png" % (suffix, suffix, suffix))


if __name__ == "__main__":
    main()

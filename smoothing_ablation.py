"""Smoothing ablation (extension option A).

Takes the saved node-reduced paths of every successful MultiRRT run (results/paths/*.pkl) and
smooths them four ways, offline (no planner is run again):

  none      the node-reduced path itself (no smoothing)
  released  the released post_processing.py method: Bezier curves built from segment midpoints
  safezone  the paper's construction: the curve at a node stays inside a circle whose radius is the
            distance from that node to the nearest (grown) obstacle, and never takes more than half
            of an adjacent segment
  checked   the released method, but at each node the curve is shrunk (0.5, 0.25, ... of the segment,
            finally no curve) until it keeps the robot-radius clearance

For each variant it reports how many runs enter an obstacle (clearance < 0) or come closer than the
robot radius, the median path length and smooth score, the largest turning angle in the path, and how
many runs exceed the maximum turning angle used for planning.

Run from the repo root:   python smoothing_ablation.py
Writes results/smoothing_ablation.csv (one row per run and variant).
"""
import csv
import glob
import math
import os
import pickle
import re
import sys
from collections import defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "original_code"))
sys.path.insert(0, HERE)
from bezier import Bezier  # noqa: E402  (original_code/bezier.py, the same class the released code uses)
import check_paths as cp  # noqa: E402

VARIANTS = ["none", "released", "safezone", "checked"]


def unit(v):
    n = float(np.hypot(*v))
    return v / n if n > 0 else v * 0.0


def smooth_path(path, cfg, mode):
    """Return the smoothed polyline (list of [x, y]) for one node-reduced path."""
    R = cfg["ROBOT_RADIUS"]
    P = [np.asarray(p, dtype=float) for p in path]
    if mode == "none" or len(P) < 3:
        return [list(p) for p in P]
    out = [list(P[0])]
    for i in range(1, len(P) - 1):
        a, p, b = P[i - 1], P[i], P[i + 1]
        if mode == "released":
            new1, new2 = 0.5 * (p + a), 0.5 * (p + b)
            out.extend(np.asarray(Bezier(list(new1), list(p), list(new2)).evaluate(5), dtype=float).tolist())
        elif mode == "safezone":
            d = max(0.0, cp.clearance(p[None, :], cfg) - R)        # distance to the grown obstacle
            d1, d2 = min(d, 0.5 * float(np.hypot(*(a - p)))), min(d, 0.5 * float(np.hypot(*(b - p))))
            if d1 <= 1e-9 or d2 <= 1e-9:
                out.append(list(p))                                 # no room to round this corner
            else:
                new1, new2 = p + d1 * unit(a - p), p + d2 * unit(b - p)
                out.extend(np.asarray(Bezier(list(new1), list(p), list(new2)).evaluate(5), dtype=float).tolist())
        elif mode == "checked":
            for frac in (0.5, 0.25, 0.125, 0.0625, 0.0):
                if frac == 0.0:
                    out.append(list(p))
                    break
                new1, new2 = p + frac * (a - p), p + frac * (b - p)
                pts = np.asarray(Bezier(list(new1), list(p), list(new2)).evaluate(5), dtype=float)
                piece = np.vstack([np.asarray(out[-1], dtype=float)[None, :], pts])
                if cp.clearance(cp.densify(piece), cfg) >= R - 1e-6:
                    out.extend(pts.tolist())
                    break
    out.append(list(P[-1]))
    return out


def f_length(paths):
    return float(np.mean([sum(math.hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(p[:-1], p[1:])) for p in paths]))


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


def max_turn_deg(paths):
    best = 0.0
    for p in paths:
        p = np.asarray(p, dtype=float)
        v = np.diff(p, axis=0)
        n = np.linalg.norm(v, axis=1)
        for j in range(len(v) - 1):
            if n[j] == 0 or n[j + 1] == 0:
                continue
            c = float(np.clip(np.dot(v[j], v[j + 1]) / (n[j] * n[j + 1]), -1, 1))
            best = max(best, math.degrees(math.acos(c)))
    return best


def category(stem):
    """(category name, planning angle limit in degrees) or None for groups this script does not use."""
    m = re.match(r"^corridor_w([0-9.]+)_multirrt_a([0-9.]+)$", stem)
    if m:
        return "corridor_a%g" % float(m.group(2)), float(m.group(2))
    m = re.match(r"^scen(\d)_multirrt(_a75)?$", stem)
    if m:
        ang = 75.0 if m.group(2) else 60.0
        return "scen%s_a%g" % (m.group(1), ang), ang
    return None


def main():
    cfgs, stats = {}, defaultdict(lambda: defaultdict(list))
    rows, skipped, mismatch, checked_runs, worst_diff = [], 0, 0, 0, 0.0
    for f in sorted(glob.glob(os.path.join(HERE, "results", "paths", "*multirrt*.pkl"))):
        stem = re.sub(r"_seed\d+\.pkl$", "", os.path.basename(f))
        cat = category(stem)
        if cat is None:
            continue
        with open(f, "rb") as fh:
            d = pickle.load(fh)
        if d["row"]["status"] != "ok" or not d.get("paths_reduced"):
            skipped += 1
            continue
        if stem not in cfgs:
            cfgs[stem] = cp.config(stem)
        cfg = cfgs[stem]
        name, limit = cat
        seed = int(d["row"]["seed"])
        reduced = d["paths_reduced"]
        for mode in VARIANTS:
            paths = [smooth_path(p, cfg, mode) for p in reduced]
            clear = min(cp.clearance(cp.densify(p), cfg) for p in paths)
            rec = dict(clear=clear, F_L=f_length(paths), F_S=f_smooth(paths), turn=max_turn_deg(paths), limit=limit)
            stats[name][mode].append(rec)
            rows.append([name, stem, seed, mode, round(clear, 3), round(rec["F_L"], 2), round(rec["F_S"], 4), round(rec["turn"], 2)])
            if mode == "released" and d.get("paths_final"):
                a1, a2 = np.asarray([x for p in paths for x in p]), np.asarray([x for p in d["paths_final"] for x in p])
                checked_runs += 1
                if a1.shape != a2.shape:
                    mismatch += 1
                else:
                    diff = float(np.abs(a1 - a2).max())
                    worst_diff = max(worst_diff, diff)
                    mismatch += diff > 1e-6

    print("Check of my re-implementation: the 'released' variant reproduces the saved final paths in %d of %d runs "
          "(largest coordinate difference %.2g)." % (checked_runs - mismatch, checked_runs, worst_diff))
    if skipped:
        print("(%d successful runs were skipped because they have no saved node-reduced path)" % skipped)
    print("\n%-14s %-9s %5s %7s %7s %9s %9s %10s %8s" % ("category", "variant", "runs", "inside", "margin",
                                                          "med F_L", "med F_S", "med turn", ">limit"))
    for name in sorted(stats):
        for mode in VARIANTS:
            v = stats[name][mode]
            cl = np.array([r["clear"] for r in v])
            R = 10
            print("%-14s %-9s %5d %7d %7d %9.0f %9.3f %9.1f %8d" % (
                name, mode, len(v), int((cl < 0).sum()), int((cl < R - 1e-6).sum()),
                np.median([r["F_L"] for r in v]), np.nanmedian([r["F_S"] for r in v]),
                np.median([r["turn"] for r in v]), int(sum(r["turn"] > r["limit"] + 1e-6 for r in v))))
        print()

    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    with open(os.path.join(HERE, "results", "smoothing_ablation.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["category", "group", "seed", "variant", "min_clearance", "F_L", "F_S", "max_turn_deg"])
        w.writerows(rows)
    print("Saved results/smoothing_ablation.csv")


if __name__ == "__main__":
    main()

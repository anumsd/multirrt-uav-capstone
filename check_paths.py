"""Check how close the saved final paths come to the obstacles.

Run from the repo root:  python check_paths.py

Every successful saved run is checked: the path is sampled every 1 unit and the clearance
(distance to the nearest obstacle edge; negative = inside an obstacle) is computed.
Per group of runs and per stage (raw tree path, node-reduced path, final smoothed path;
baselines only have raw paths) it reports
  inside = runs whose path enters an obstacle (clearance < 0)
  margin = runs whose path comes closer to an obstacle than the robot radius (clearance < R)
The planners keep their straight segments outside the obstacles grown by R, so only the Bezier
smoothing of MultiRRT can break this (the released post_processing.py does not re-check the
smoothed path). Writes results/path_clearance.csv (one row per run).
"""
import csv
import glob
import importlib
import os
import pickle
import re
import sys
from collections import defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "original_code"))
sys.path.insert(0, HERE)
import corridor_map  # noqa: E402


def config(stem):
    m = re.match(r"corridor_w([0-9.]+)_", stem)
    if m:
        return corridor_map.corridor_config(float(m.group(1)))
    m = re.match(r"scen(\d)_", stem)
    cm = importlib.import_module("CreateModel%s" % m.group(1))
    return {k: v for k, v in vars(cm).items() if k.isupper()}


def densify(path, step=1.0):
    p = np.asarray(path, dtype=float)
    out = [p[:1]]
    for a, b in zip(p[:-1], p[1:]):
        n = max(int(np.ceil(np.hypot(*(b - a)) / step)), 1)
        t = np.linspace(0, 1, n + 1)[1:, None]
        out.append(a + (b - a) * t)
    return np.vstack(out)


def clearance(points, cfg):
    best = np.inf
    for (ox, oy, w, h) in (cfg.get("OBS_RECTANGLE") or []):
        x, y = points[:, 0], points[:, 1]
        dx = np.maximum(np.maximum(ox - x, x - (ox + w)), 0)
        dy = np.maximum(np.maximum(oy - y, y - (oy + h)), 0)
        d = np.hypot(dx, dy)
        inside = (dx == 0) & (dy == 0)
        depth = np.minimum.reduce([x - ox, ox + w - x, y - oy, oy + h - y])
        d = np.where(inside, -depth, d)
        best = min(best, float(d.min()))
    for (cx, cy, r) in (cfg.get("OBS_CIRCLE") or []):
        d = np.hypot(points[:, 0] - cx, points[:, 1] - cy) - r
        best = min(best, float(d.min()))
    return best


def main():
    groups = defaultdict(lambda: defaultdict(list))   # group -> stage -> [(seed, clearance, R)]
    per_run = {}
    cfgs = {}
    for f in sorted(glob.glob(os.path.join(HERE, "results", "paths", "*.pkl"))):
        stem = re.sub(r"_seed\d+\.pkl$", "", os.path.basename(f))
        with open(f, "rb") as fh:
            d = pickle.load(fh)
        if d["row"]["status"] != "ok":
            continue
        if stem not in cfgs:
            cfgs[stem] = config(stem)
        cfg = cfgs[stem]
        seed = int(d["row"]["seed"])
        stages = {"raw": d.get("paths_raw")}
        if d.get("paths_reduced"):
            stages["reduced"] = d["paths_reduced"]
        if d.get("paths_final"):
            stages["final"] = d["paths_final"]
        res = {}
        for name, paths in stages.items():
            res[name] = min(clearance(densify(p), cfg) for p in paths)
            groups[stem][name].append((seed, res[name], cfg["ROBOT_RADIUS"]))
        per_run[(stem, seed)] = res

    print("%-30s %-8s %5s %7s %8s %11s %13s" % ("group", "stage", "runs", "inside", "margin", "min clear.", "median clear."))
    for stem in sorted(groups):
        for name in ("raw", "reduced", "final"):
            v = groups[stem].get(name)
            if not v:
                continue
            cl = np.array([c for _, c, _ in v])
            R = v[0][2]
            print("%-30s %-8s %5d %7d %8d %11.1f %13.1f" % (stem, name, len(v), int((cl < 0).sum()), int((cl < R).sum()),
                                                           cl.min(), float(np.median(cl))))

    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    rows = []
    with open(os.path.join(HERE, "results", "path_clearance.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["group", "seed", "min_clearance", "clearance_raw", "clearance_reduced", "clearance_final"])
        for (stem, seed), res in sorted(per_run.items()):
            reported = res.get("final", res["raw"])      # the path that is actually flown
            rows.append((stem, seed, reported))
            w.writerow([stem, seed, round(reported, 3), round(res["raw"], 3),
                        round(res["reduced"], 3) if "reduced" in res else "",
                        round(res["final"], 3) if "final" in res else ""])
    worst = sorted(rows, key=lambda r: r[2])[:5]
    print("\nfive smallest clearances of the reported (final) paths (negative = inside an obstacle):")
    for stem, seed, c in worst:
        print("  %s seed %d: %.1f" % (stem, seed, c))
    print("\nSaved results/path_clearance.csv")


if __name__ == "__main__":
    main()

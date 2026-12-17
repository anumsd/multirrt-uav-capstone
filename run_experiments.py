"""Seeded batch runner for MultiRRT, RRT* and RRT*-Smart.

Put this file in the repo root, next to the original_code/ folder.

The planners come unchanged from original_code/ (MIT licence, Khuat et al. 2025).
original_code/post_processing.py cannot be imported as a function, so its two
functions (remove_residual_node, curve_path) are copied below, with the only change
that the robot radius is passed in instead of read from a global.

Usage (from the repo root):
    python run_experiments.py --scenario 1 --method rrtstar  --seeds 0
    python run_experiments.py --scenario 1 --method multirrt --seeds 0-9
    python run_experiments.py --scenario 2 --method rrtsmart --seeds 0-9
    python run_experiments.py --scenario 1 --method multirrt --seeds 0-9 --angle 75
    python run_experiments.py --scenario corridor --gap 80 --method multirrt --angle 45 --seeds 0-29
    python run_experiments.py --scenario corridor --gap 80 --method multirrt --angle 45 --seeds 0-29 --max-iter 20000

Each (scenario, method[, angle]) writes its own CSV in results/raw/, so several
terminals can run different methods at the same time. Seeds already in the CSV are
skipped, so an interrupted run can be restarted. A failed run is recorded with its
status and is never retried.
"""
import argparse
import csv
import importlib
import io
import math
import os
import pickle
import random
import sys
import time
from contextlib import redirect_stdout

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "original_code"))

from utils import Node, is_collision, min_distance_to_obs  # noqa: E402  (original_code/utils.py)
from bezier import Bezier  # noqa: E402  (original_code/bezier.py)
import corridor_map  # noqa: E402  (corridor_map.py in the repo root)

PLANNERS = {
    "multirrt": ("constraint_rrt", "RRT"),
    "rrtstar": ("compare_rrt_star", "RRTStar"),
    "rrtsmart": ("compare_rrt_smart", "RrtStarSmart"),
}
COLUMNS = ["scenario", "method", "angle_deg", "seed", "status",
           "F_L", "F_S", "F_T", "fs_search", "fs_reduced"]
NAN = float("nan")


# ---------------------------------------------------------------- configuration
def configure(mod, scenario, angle_deg=None, gap=None, max_iter=None):
    """Load CreateModel<scenario> and push its settings into the planner module.

    The released scripts pick the scenario with a hard-coded `scenario = 1` and
    `from CreateModel1 import *`. The planner classes read these names as module
    globals at run time, so overwriting them here switches scenario (or angle).
    """
    if scenario == "corridor":
        cfg = corridor_map.corridor_config(gap)
    else:
        cm = importlib.import_module("CreateModel%d" % scenario)
        cfg = {k: v for k, v in vars(cm).items() if k.isupper()}
    if angle_deg is not None:
        cfg["MAX_ANGLE"] = math.radians(angle_deg)
    if max_iter is not None:
        cfg["MAX_ITER"] = int(max_iter)
    # Some maps (e.g. scenario 4) have no rectangles. The released utils.py accepts
    # OBS_CIRCLE = None but loops over OBS_RECTANGLE, so an empty list is used instead.
    # It means "no rectangles", exactly as None does, and changes nothing for scenarios 1 and 2.
    if cfg.get("OBS_RECTANGLE") is None:
        cfg["OBS_RECTANGLE"] = []
    vars(mod).update(cfg)
    return cfg


# ------------------------------------------- copied from original_code/post_processing.py
def remove_residual_node(path, start, goal, obs_rectangle, obs_circle, delta):
    new_path = [start]
    count = 500
    while new_path[-1] != goal and count > 0:
        for i in range(len(path)):
            if not is_collision(Node(new_path[-1]), Node(path[i]), obs_rectangle, obs_circle, delta):
                new_path.append(path[i])
                break
        count -= 1
    return count, new_path


def curve_path(path, obs_rectangle, obs_circle, delta):
    # In the released script `delta` and ROBOT_RADIUS are the same value.
    new_path = [path[0]]
    for i in range(1, len(path) - 1):
        p = path[i]
        # `dis` is not used afterwards in the released code; kept so timing matches.
        dis = delta + min_distance_to_obs(Node(p), obs_rectangle, obs_circle, delta)  # noqa: F841

        p1 = path[i - 1]
        p2 = path[i + 1]
        new1 = [0.5 * (p[0] + p1[0]), 0.5 * (p[1] + p1[1])]
        new2 = [0.5 * (p[0] + p2[0]), 0.5 * (p[1] + p2[1])]

        bs = Bezier(new1, p, new2)
        out = bs.evaluate(5)
        new_path.extend(out)

    new_path.append(path[-1])
    return new_path


# ---------------------------------------------------------------------- metrics
def f_length(paths):
    """F_L: mean over the UAV paths of the summed segment lengths (paper Eq. 35)."""
    lengths = []
    for p in paths:
        p = np.asarray(p, dtype=float)
        lengths.append(float(np.sum(np.linalg.norm(np.diff(p, axis=0), axis=1))))
    return float(np.mean(lengths))


def f_smooth(paths):
    """F_S: mean turning angle in radians (0 = straight), averaged per path, then over
    paths (paper Eqs. 2 and 36). Zero-length segments are skipped."""
    per_path = []
    for p in paths:
        v = np.diff(np.asarray(p, dtype=float), axis=0)
        n = np.linalg.norm(v, axis=1)
        angles = []
        for j in range(len(v) - 1):
            if n[j] == 0 or n[j + 1] == 0:
                continue
            c = float(np.clip(np.dot(v[j], v[j + 1]) / (n[j] * n[j + 1]), -1.0, 1.0))
            angles.append(math.acos(c))
        if angles:
            per_path.append(float(np.mean(angles)))
    return float(np.mean(per_path)) if per_path else NAN


# ---------------------------------------------------------------------- one run
def run_one(method, scenario, seed, angle_deg, gap=None, max_iter=None):
    modname, clsname = PLANNERS[method]
    mod = importlib.import_module(modname)
    cfg = configure(mod, scenario, angle_deg if method == "multirrt" else None, gap, max_iter)
    used_angle = round(math.degrees(cfg["MAX_ANGLE"]), 3) if method == "multirrt" else ""

    label = "corridor_w%g" % gap if scenario == "corridor" else scenario
    row = {"scenario": label, "method": method, "angle_deg": used_angle, "seed": seed,
           "status": "ok", "F_L": NAN, "F_S": NAN, "F_T": NAN, "fs_search": NAN, "fs_reduced": NAN}

    random.seed(seed)
    np.random.seed(seed)

    planner = getattr(mod, clsname)(cfg["START"], cfg["GOALS"])
    t0 = time.perf_counter()
    with redirect_stdout(io.StringIO()):
        success, paths = planner.planning()
    t_plan = time.perf_counter() - t0
    row["F_T"] = t_plan

    if not success:
        row["status"] = "search_failed"
        return row, {"paths_raw": paths}

    if method != "multirrt":
        row["F_L"] = f_length(paths)
        row["F_S"] = f_smooth(paths)
        row["fs_search"] = row["F_S"]
        return row, {"paths_raw": paths}

    # MultiRRT: node reduction + Bezier smoothing, timed together with the search,
    # as in the released scripts (pt += time of post-processing).
    t1 = time.perf_counter()
    reduced, final = [], []
    for k in range(len(cfg["GOALS"])):
        count, rp = remove_residual_node(paths[k], cfg["START"], cfg["GOALS"][k],
                                         cfg["OBS_RECTANGLE"], cfg["OBS_CIRCLE"], cfg["ROBOT_RADIUS"])
        if count == 0:
            row["status"] = "postproc_failed"
            row["F_T"] = t_plan + (time.perf_counter() - t1)
            return row, {"paths_raw": paths}
        reduced.append(rp)
        final.append(curve_path(rp, cfg["OBS_RECTANGLE"], cfg["OBS_CIRCLE"], cfg["ROBOT_RADIUS"]))
    row["F_T"] = t_plan + (time.perf_counter() - t1)

    row["F_L"] = f_length(final)
    row["F_S"] = f_smooth(final)
    row["fs_search"] = f_smooth(paths)
    row["fs_reduced"] = f_smooth(reduced)
    return row, {"paths_raw": paths, "paths_reduced": reduced, "paths_final": final}


# -------------------------------------------------------------------------- cli
def parse_seeds(text):
    seeds = []
    for part in text.split(","):
        if "-" in part:
            a, b = part.split("-")
            seeds.extend(range(int(a), int(b) + 1))
        else:
            seeds.append(int(part))
    return seeds


def clean(v):
    return "" if isinstance(v, float) and math.isnan(v) else v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenario", required=True, choices=["1", "2", "3", "4", "corridor"])
    ap.add_argument("--gap", type=float, default=None, help="gap width, only for --scenario corridor")
    ap.add_argument("--max-iter", type=int, default=None,
                    help="iteration budget (default: the value in the map file, 5000). Results get an _i<N> suffix.")
    ap.add_argument("--method", required=True, choices=list(PLANNERS))
    ap.add_argument("--seeds", default="0-9", help='e.g. "0-9" or "0,1,2"')
    ap.add_argument("--angle", type=float, default=None,
                    help="MultiRRT max turning angle in degrees (default: value in CreateModel)")
    args = ap.parse_args()
    if args.scenario == "corridor" and args.gap is None:
        ap.error("--scenario corridor needs --gap")
    scen = "corridor" if args.scenario == "corridor" else int(args.scenario)

    tag = "" if args.angle is None else "_a%g" % args.angle
    if args.max_iter is not None:
        tag += "_i%d" % args.max_iter
    if scen == "corridor":
        name = "corridor_w%g_%s%s" % (args.gap, args.method, tag)
    else:
        name = "scen%d_%s%s" % (scen, args.method, tag)
    os.makedirs(os.path.join(HERE, "results", "raw"), exist_ok=True)
    os.makedirs(os.path.join(HERE, "results", "paths"), exist_ok=True)
    csv_path = os.path.join(HERE, "results", "raw", name + ".csv")

    done = set()
    if os.path.exists(csv_path):
        with open(csv_path, newline="") as f:
            done = {int(r["seed"]) for r in csv.DictReader(f)}

    for seed in parse_seeds(args.seeds):
        if seed in done:
            print("seed %d already in %s, skipping" % (seed, name))
            continue
        row, paths = run_one(args.method, scen, seed, args.angle, args.gap, args.max_iter)
        new_file = not os.path.exists(csv_path)
        with open(csv_path, "a", newline="") as f:
            w = csv.DictWriter(f, fieldnames=COLUMNS)
            if new_file:
                w.writeheader()
            w.writerow({k: clean(row[k]) for k in COLUMNS})
        with open(os.path.join(HERE, "results", "paths", "%s_seed%d.pkl" % (name, seed)), "wb") as f:
            pickle.dump({"row": row, **paths}, f)
        print("%s seed %d: %s  F_L=%s  F_S=%s  F_T=%.2fs" % (
            name, seed, row["status"],
            "%.1f" % row["F_L"] if not math.isnan(row["F_L"]) else "-",
            "%.3f" % row["F_S"] if not math.isnan(row["F_S"]) else "-",
            row["F_T"]))


if __name__ == "__main__":
    main()

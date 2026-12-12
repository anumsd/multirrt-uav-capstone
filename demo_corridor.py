"""Plot MultiRRT paths on the corridor map (live demo, one saved run, or a gallery).

Live demo (runs MultiRRT now, a few seconds):
    python demo_corridor.py --gap 100 --angle 60 --seed 100
One saved run (no computing, reads results/paths):
    python demo_corridor.py --gap 100 --angle 60 --seed 100 --saved
Gallery for the paper (first successful seed of each cell, from saved results):
    python demo_corridor.py --gallery
Add --no-show to only save the picture (results/figures/).
"""
import argparse
import glob
import os
import pickle
import re

import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np

import corridor_map

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "results", "figures")
COLORS = ["tab:blue", "tab:orange", "tab:green"]


def draw_map(ax, gap):
    cfg = corridor_map.corridor_config(gap)
    for (ox, oy, w, h) in cfg["OBS_RECTANGLE"]:
        ax.add_patch(patches.Rectangle((ox, oy), w, h, facecolor="black"))
    ax.plot(*cfg["START"], "ks", markersize=7)
    for g, c in zip(cfg["GOALS"], COLORS):
        ax.plot(*g, "s", color=c, markersize=7)
    ax.set_xlim(0, cfg["XDIM"]); ax.set_ylim(0, cfg["YDIM"]); ax.set_aspect("equal")


def draw_paths(ax, data):
    for path in data.get("paths_raw") or []:
        if len(path):
            p = np.asarray(path, dtype=float)
            ax.plot(p[:, 0], p[:, 1], color="lightgray", linewidth=1, zorder=1)
    for path, c in zip(data.get("paths_final") or [], COLORS):
        p = np.asarray(path, dtype=float)
        ax.plot(p[:, 0], p[:, 1], color=c, linewidth=2, zorder=2)


def title(row):
    if row["status"] != "ok":
        return "seed %s: %s" % (row["seed"], row["status"])
    return "seed %s: F_L %.0f m, F_S %.3f rad" % (row["seed"], row["F_L"], row["F_S"])


def one(args):
    name = "corridor_w%g_multirrt_a%g_seed%d" % (args.gap, args.angle, args.seed)
    if args.saved:
        with open(os.path.join(HERE, "results", "paths", name + ".pkl"), "rb") as f:
            data = pickle.load(f)
        row = data["row"]
    else:
        import run_experiments as r
        row, data = r.run_one("multirrt", "corridor", args.seed, args.angle, args.gap)
    fig, ax = plt.subplots(figsize=(7, 5.6))
    draw_map(ax, args.gap); draw_paths(ax, data)
    ax.set_title("MultiRRT, gap %g, max turn %g deg, %s" % (args.gap, args.angle, title(row)), fontsize=9)
    ax.set_xlabel("x [m]"); ax.set_ylabel("y [m]")
    fig.tight_layout()
    os.makedirs(FIG, exist_ok=True)
    out = os.path.join(FIG, "demo_" + name + ".png")
    fig.savefig(out, dpi=150)
    print("saved", out, "|", title(row))
    if not args.no_show:
        plt.show()


def gallery(args):
    angles, widths = [45, 60, 75], [60, 100, 200]
    fig, axes = plt.subplots(len(angles), len(widths), figsize=(11, 9))
    for i, a in enumerate(angles):
        for j, w in enumerate(widths):
            ax = axes[i][j]
            draw_map(ax, w)
            found = None
            files = glob.glob(os.path.join(HERE, "results", "paths", "corridor_w%g_multirrt_a%g_seed*.pkl" % (w, a)))
            files.sort(key=lambda p: int(re.search(r"seed(\d+)\.pkl$", p).group(1)))
            for p in files:
                with open(p, "rb") as f:
                    d = pickle.load(f)
                if d["row"]["status"] == "ok":
                    found = d
                    break
            if found:
                draw_paths(ax, found)
                ax.set_title("%g deg, gap %g (seed %s)" % (a, w, found["row"]["seed"]), fontsize=9)
            else:
                ax.set_title("%g deg, gap %g: no success" % (a, w), fontsize=9)
            ax.set_xticks([]); ax.set_yticks([])
    fig.suptitle("MultiRRT paths through the corridor (first successful seed in each cell)", fontsize=11)
    fig.tight_layout()
    os.makedirs(FIG, exist_ok=True)
    out = os.path.join(FIG, "corridor_gallery.png")
    fig.savefig(out, dpi=150)
    print("saved", out)
    if not args.no_show:
        plt.show()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--gap", type=float, default=100)
    ap.add_argument("--angle", type=float, default=60)
    ap.add_argument("--seed", type=int, default=100)
    ap.add_argument("--saved", action="store_true")
    ap.add_argument("--gallery", action="store_true")
    ap.add_argument("--no-show", action="store_true")
    a = ap.parse_args()
    gallery(a) if a.gallery else one(a)

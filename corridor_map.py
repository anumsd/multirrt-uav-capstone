"""Staggered-wall corridor map for the extension (turning angle by passage width).

Two horizontal walls cross the 1000 x 800 map. Each has one gap. The lower wall's gap is
on the right and the upper wall's gap is on the left, so every path must go up through
the right gap, travel sideways, and go up through the left gap. The three goals are
above both walls. Everything else (robot radius, step length, iterations) is copied
from the released CreateModel2.py.

Run `python corridor_map.py` to print a feasibility table and save a preview picture.
"""
import os

import numpy as np

XDIM, YDIM = 1000, 800
WALL_A_Y, WALL_B_Y, WALL_THICK = 250, 530, 40   # lower wall A, upper wall B
GAP_A_X, GAP_B_X = 700, 300                      # gap centres: A on the right, B on the left
START = [80, 80]
GOALS = [[120, 700], [500, 720], [880, 700]]
ROBOT_RADIUS = 10
DEFAULT_WIDTHS = [40, 60, 80, 120, 200]


def corridor_config(gap, max_angle_deg=60.0, gap_a_x=GAP_A_X, gap_b_x=GAP_B_X):
    """Settings in the same names as the released CreateModel*.py files."""
    def wall(y, cx):
        left_end = cx - gap / 2.0
        right_start = cx + gap / 2.0
        return [[0, y, left_end, WALL_THICK],
                [right_start, y, XDIM - right_start, WALL_THICK]]

    return dict(
        XDIM=XDIM, YDIM=YDIM, X_RANGE=[0, XDIM], Y_RANGE=[0, YDIM],
        START=list(START), GOALS=[list(g) for g in GOALS],
        OBS_RECTANGLE=wall(WALL_A_Y, gap_a_x) + wall(WALL_B_Y, gap_b_x),
        OBS_CIRCLE=None,
        ROBOT_RADIUS=ROBOT_RADIUS, MAX_ANGLE=np.deg2rad(max_angle_deg),
        STEP_LENGTH=50, GOAL_SAMPLE_RATE=0.01, SEARCH_RADIUS=80, MAX_ITER=5000)


def reachable(cfg, cell=5):
    """Turn-free check: is there ANY collision-free path from the start to every goal?

    Obstacles are grown by the robot radius, the map is put on a grid, and connected
    free cells are labelled. This shows the map is not blocked; it does NOT show that a
    path respecting a turning limit exists. Valid for corridors of at least 10 units.
    """
    from scipy import ndimage
    xs = np.arange(0, cfg["XDIM"] + 1, cell)
    ys = np.arange(0, cfg["YDIM"] + 1, cell)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    free = np.ones(X.shape, dtype=bool)
    r = cfg["ROBOT_RADIUS"]
    for (ox, oy, w, h) in cfg["OBS_RECTANGLE"]:
        free &= ~((X >= ox - r) & (X <= ox + w + r) & (Y >= oy - r) & (Y <= oy + h + r))
    labels, _ = ndimage.label(free, structure=np.ones((3, 3)))

    def lab(p):
        return labels[int(round(p[0] / cell)), int(round(p[1] / cell))]

    s = lab(cfg["START"])
    return s != 0 and all(lab(g) == s for g in cfg["GOALS"])


def preview(gap=80, path="results/figures/corridor_map_w%g.png"):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.patches as patches
    import matplotlib.pyplot as plt
    cfg = corridor_config(gap)
    fig, ax = plt.subplots(figsize=(7, 5.6))
    for (ox, oy, w, h) in cfg["OBS_RECTANGLE"]:
        ax.add_patch(patches.Rectangle((ox, oy), w, h, facecolor="black"))
        r = cfg["ROBOT_RADIUS"]
        ax.add_patch(patches.Rectangle((ox - r, oy - r), w + 2 * r, h + 2 * r, fill=False,
                                       edgecolor="gray", linestyle="--", linewidth=0.8))
    ax.plot(*cfg["START"], "bs", markersize=9, label="start")
    gx, gy = zip(*cfg["GOALS"])
    ax.plot(gx, gy, "rs", markersize=9, label="goals")
    ax.set_xlim(0, cfg["XDIM"]); ax.set_ylim(0, cfg["YDIM"]); ax.set_aspect("equal")
    ax.set_xlabel("x [m]"); ax.set_ylabel("y [m]")
    ax.set_title("Corridor map, gap width %g (dashed = obstacles grown by robot radius)" % gap, fontsize=9)
    ax.legend(loc="lower center", ncol=2)
    out = path % gap
    os.makedirs(os.path.dirname(out), exist_ok=True)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


if __name__ == "__main__":
    print("gap width | free corridor | any path exists (turn-free)")
    for w in DEFAULT_WIDTHS:
        print("%9g | %13g | %s" % (w, w - 2 * ROBOT_RADIUS, reachable(corridor_config(w))))
    print("saved", preview(80))

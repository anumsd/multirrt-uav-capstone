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


def shortest_length(cfg):
    """Geometric lower bound for F_L: shortest collision-free path from the start to each goal
    (ignoring any turning limit), with obstacles grown by the robot radius, averaged over the goals.
    Visibility graph over the grown rectangles' corners plus Dijkstra.
    """
    import heapq
    r = cfg["ROBOT_RADIUS"]
    boxes = [(ox - r, oy - r, ox + w + r, oy + h + r) for (ox, oy, w, h) in cfg["OBS_RECTANGLE"]]
    nodes = [tuple(cfg["START"])] + [tuple(g) for g in cfg["GOALS"]]
    for (x0, y0, x1, y1) in boxes:
        nodes += [c for c in ((x0, y0), (x0, y1), (x1, y0), (x1, y1))
                  if 0 <= c[0] <= cfg["XDIM"] and 0 <= c[1] <= cfg["YDIM"]]   # only corners inside the map
    big = 1e6                                                                # the map border is a wall too
    boxes += [(-big, -big, 0, big), (cfg["XDIM"], -big, big, big), (-big, -big, big, 0), (-big, cfg["YDIM"], big, big)]

    def blocked(a, b):
        for (x0, y0, x1, y1) in boxes:
            t0, t1 = 0.0, 1.0
            dx, dy = b[0] - a[0], b[1] - a[1]
            for p, q in ((-dx, a[0] - x0), (dx, x1 - a[0]), (-dy, a[1] - y0), (dy, y1 - a[1])):
                if p == 0:
                    if q <= 0:
                        t0, t1 = 1.0, 0.0
                        break
                else:
                    t = q / p
                    if p < 0:
                        t0 = max(t0, t)
                    else:
                        t1 = min(t1, t)
            if t1 - t0 > 1e-9:
                tm = (t0 + t1) / 2
                mx, my = a[0] + tm * dx, a[1] + tm * dy
                if x0 + 1e-6 < mx < x1 - 1e-6 and y0 + 1e-6 < my < y1 - 1e-6:
                    return True
        return False

    n = len(nodes)
    dist = [float("inf")] * n
    dist[0] = 0.0
    heap = [(0.0, 0)]
    while heap:
        d, i = heapq.heappop(heap)
        if d > dist[i]:
            continue
        for j in range(n):
            if j == i:
                continue
            w = float(np.hypot(nodes[i][0] - nodes[j][0], nodes[i][1] - nodes[j][1]))
            if d + w < dist[j] and not blocked(nodes[i], nodes[j]):
                dist[j] = d + w
                heapq.heappush(heap, (d + w, j))
    return float(np.mean(dist[1:1 + len(cfg["GOALS"])]))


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
    print("gap width | free corridor | any path exists (turn-free) | shortest possible F_L [m]")
    for w in DEFAULT_WIDTHS:
        c = corridor_config(w)
        print("%9g | %13g | %-27s | %.0f" % (w, w - 2 * ROBOT_RADIUS, reachable(c), shortest_length(c)))
    print("saved", preview(80))

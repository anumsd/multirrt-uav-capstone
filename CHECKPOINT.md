# Checkpoint: reproduction of MultiRRT (Khuat et al., IEEE TVT 2025), scenarios 1 and 2

Everything below comes from my own seeded runs (`run_experiments.py`, summarised by `analyze_results.py`). Raw per-run results are in `results/raw/`, the saved paths in `results/paths/`, the summary table in `results/summary.csv`, and the figures in `results/figures/`. For each scenario there are two figures with panels for F_L, F_S and F_T: `scen<N>_paperstyle.png`, drawn with the rule used by the paper's own plotting code, and `scen<N>_boxplots.png`, a standard box plot (median, quartiles; the F_T panel uses a log axis). The planners are the released code in `original_code/` (see `NOTES.md`).

## Setup
- Methods: MultiRRT (released `constraint_rrt.py`, then node reduction and Bezier smoothing as in `post_processing.py`), RRT* and RRT*-Smart (released `compare_*.py`).
- Seeds: 0 to 9 for RRT* and RRT*-Smart (10 runs per scenario, as in the paper). MultiRRT uses seeds 0 to 39 at 60 degrees, because many runs fail and a box plot needs enough successes. Seeds 0 to 9 at 75 degrees in scenario 1.
- Statistics use **successful runs only**; the success rate counts every attempted seed. A failed run is recorded and never retried.
- F_L and F_S are recomputed from the saved paths with the rules of the released `analys_length.py` and `analys_smooth.py` (F_S is the mean turning angle in radians). F_T for MultiRRT is the tree search plus node reduction plus Bezier smoothing, as in the released scripts.
- Software: Python 3.14, NumPy 2.4.4, SciPy 1.17.1, Matplotlib 3.11.2, on a Windows computer. RRT*-Smart ran two processes at a time, so its times may be slightly inflated. The other methods ran one at a time.
- Same seed numbers are used for every method, but the methods do not share random streams, so the comparison is between distributions, not paired runs.

## What the paper's figures show
The released `analys_length.py` (and its smooth and time counterparts) draws each box with the **mean** as the central line, the box spanning mean +/- 0.52 standard deviations (the 30th to 70th percentile of a fitted normal), whiskers at the minimum and maximum, and no outliers. So the paper's central lines are means, and I compare them with my **means** below (standard deviations are population standard deviations, as in `numpy`, like the paper's code). Medians are in `results/summary.csv`. The paper values are approximate, read by eye from Figs 13 to 15.

## Means: mine against the paper
Mine is mean (standard deviation) over successful runs.

**Scenario 1**

| Method | n ok / n run | F_L mine (m) | F_L paper | F_S mine | F_S paper | F_T mine (s) | F_T paper (s) |
|---|---|---|---|---|---|---|---|
| RRT* | 10/10 | 1369 (87) | ~1330 | 0.678 (0.061) | ~0.67 | 23.0 (4.3) | ~3 |
| RRT*-Smart | 10/10 | 1183 (47) | ~1160 | 0.862 (0.065) | ~0.85 | 533.6 (134.6) | ~38 |
| MultiRRT (60 deg) | 17/40 | 1135 (99) | ~1150 | 0.142 (0.017) | ~0.13 | 3.5 (0.8) | <1 |

**Scenario 2**

| Method | n ok / n run | F_L mine (m) | F_L paper | F_S mine | F_S paper | F_T mine (s) | F_T paper (s) |
|---|---|---|---|---|---|---|---|
| RRT* | 10/10 | 1247 (96) | ~1290 | 0.648 (0.053) | ~0.67 | 22.0 (1.8) | ~3.5 |
| RRT*-Smart | 10/10 | 1132 (106) | ~1110 | 0.722 (0.103) | ~0.76 | 507.2 (123.8) | ~39 |
| MultiRRT (60 deg) | 30/40 | 1064 (74) | ~1050 | 0.103 (0.011) | ~0.10 | 3.8 (1.4) | ~0.5 |

## Ratios of baseline means to MultiRRT (60 deg)

| Scenario, baseline | F_S mine [paper] | F_L mine [paper] | F_T mine [paper] |
|---|---|---|---|
| 1, RRT* | x4.8 [x5.2] | x1.21 [x1.16] | x6.6 [x3.0] |
| 1, RRT*-Smart | x6.1 [x6.5] | x1.04 [x1.01] | x152 [x38] |
| 2, RRT* | x6.3 [x6.7] | x1.17 [x1.23] | x5.8 [x7.0] |
| 2, RRT*-Smart | x7.0 [x7.6] | x1.06 [x1.06] | x134 [x78] |

The paper's time ratios use "under 1 s" as 1 s, so they are lower bounds in scenario 1.

## Claims checked

| Paper claim | Result |
|---|---|
| Smooth score at least 3 times better than the other algorithms | Reproduced: 4.8 to 7.0 times better than both baselines in both scenarios (paper, by eye: 5.2 to 7.6). |
| MultiRRT has the lowest computation time | Ranking reproduced in both scenarios. Absolute times are not comparable: my RRT* is about 6 to 8 times slower than the paper's and my RRT*-Smart about 13 to 14 times slower. Dividing MultiRRT's 3.5 to 3.8 s by that range gives roughly 0.25 to 0.6 s, consistent with "under 1 s", but this is only a rough scaling. |
| MultiRRT has the shortest paths | Ranking reproduced (MultiRRT < RRT*-Smart < RRT* in both scenarios), among successful MultiRRT runs only. Against RRT* the advantage is clear (17% to 21% in the means). Against RRT*-Smart it is small and within the spread: 4% in scenario 1 (1135 vs 1183 m, with standard deviations 99 and 47), which matches the paper's near-tie there, and 6% in scenario 2 (1064 vs 1132 m, standard deviations 74 and 106), the same as the paper's by-eye gap. |
| All methods find collision-free paths (the paper reports no failures) | **Not reproduced for MultiRRT.** At 60 degrees it succeeds on 17 of 40 seeds in scenario 1 (42.5%, 95% interval about 29% to 58%) and 30 of 40 in scenario 2 (75%, about 60% to 86%). The two success rates differ (Fisher exact test, p about 0.006). RRT* and RRT*-Smart succeed on 10 of 10 in both scenarios. |

## Turning angle: code 60 degrees, paper 75 degrees
The paper states a maximum turning angle of 75 degrees (Table I); the released `CreateModel*.py` files all set 60. Scenario 1 with 75 degrees, seeds 0 to 9: 7 of 10 runs succeed (70%, 95% interval about 40% to 89%), with mean F_L 1193 m (median 1122 m), F_S 0.134 and F_T 3.5 s. With 10 runs this is not statistically distinguishable from 17 of 40 at 60 degrees (Fisher exact test, p about 0.16), so I cannot yet say that 75 degrees succeeds more often. Failures at both angles are mostly search failures (5000 iterations without reaching all three goals); a few are post-processing failures (node reduction could not connect a path, for example seed 35 in scenario 1 and seed 19 in scenario 2 at 60 degrees).

## Things to keep in mind
- MultiRRT's length, smoothness and time statistics are conditional on success. If failures happen on harder samples, its path statistics may look better than they would on all runs. The paper does not discuss this.
- MultiRRT's scenario 1 mean length is raised by two long runs (about 1270 m and 1470 m); its median is 1100 m.
- F_S compares different things: the baselines save raw planner paths, while MultiRRT's final paths are node-reduced and Bezier-smoothed. The runner also records F_S for MultiRRT's raw search path and for the node-reduced path (`fs_search`, `fs_reduced` in the CSVs), which I will use to show how much of the gap comes from the Bezier step.
- In the released code, node reduction checks collisions only; the paper says it also checks the turning-angle constraint. I will measure the largest turning angle in the final paths.
- 10 runs per baseline (as in the paper) is a small sample, and the paper values are read by eye from small figures, so comparisons are approximate.

## Next (to the final report, 18 December)
1. Optionally, more 75 degree seeds in scenario 1 and a scenario 2 run, so that 60 and 75 degrees are compared on 40 seeds each.
2. Build the staggered-wall corridor map, pilot it, and run the width-by-angle grid (30 seeded trials per pair, failures counted, never retried), with RRT* as the unconstrained reference.
3. Check the feasibility of the hardest (width, angle) pairs geometrically before interpreting failures.
4. Write the IEEE-format paper and finish the README.

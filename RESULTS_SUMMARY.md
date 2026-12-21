# Results summary (every number comes from my own runs; commands that produce each part are given)

Reproduce with: `python analyze_results.py` (scenarios 1 to 4), `python analyze_extension.py` and `python analyze_extension.py --min-clearance 0` (corridor), `python check_paths.py` (path safety), `python corridor_map.py` (geometric lower bound).
Seeds: baselines 0 to 9; MultiRRT 0 to 39 (scenarios 1 to 4); corridor grid 100 to 129 (pilot seeds 0 to 19 are in `results/pilot_corridor/`). A failed run is recorded and never retried. Statistics use successful runs only. "Success" means all three goals reached within 5000 iterations unless stated otherwise.

## 1. Reproduction of Figs 13 to 15 (means, as in the paper's plotting code; standard deviation in brackets)

**Scenario 1**

| Method | runs ok | F_L (m) | F_S (rad) | F_T (s) |
|---|---|---|---|---|
| RRT* | 10/10 | 1369 (87) | 0.678 (0.061) | 23.0 (4.3) |
| RRT*-Smart | 10/10 | 1183 (47) | 0.862 (0.065) | 533.6 (134.6) |
| MultiRRT, 60 deg (code) | 17/40 | 1135 (99) | 0.142 (0.017) | 3.5 (0.8) |
| MultiRRT, 75 deg (paper) | 36/40 | 1150 (114) | 0.137 (0.015) | 4.4 (2.2) |

**Scenario 2**

| Method | runs ok | F_L (m) | F_S (rad) | F_T (s) |
|---|---|---|---|---|
| RRT* | 10/10 | 1247 (96) | 0.648 (0.053) | 22.0 (1.8) |
| RRT*-Smart | 10/10 | 1132 (106) | 0.722 (0.103) | 507.2 (123.8) |
| MultiRRT, 60 deg | 30/40 | 1064 (74) | 0.103 (0.011) | 3.8 (1.4) |
| MultiRRT, 75 deg | 33/40 | 1067 (85) | 0.109 (0.015) | 4.8 (2.0) |

**Scenarios 3 and 4 (extra; I did not read the paper's values for these)**

| Scenario, method | runs ok | F_L (m) | F_S (rad) | F_T (s) |
|---|---|---|---|---|
| 3, RRT* | 10/10 | 1308 (63) | 0.658 (0.056) | 35.2 (10.9) |
| 3, RRT*-Smart | 10/10 | 1094 (34) | 0.930 (0.177) | 485.1 (737.4), includes one 2695 s run |
| 3, MultiRRT 60 | 38/40 | 1070 (106) | 0.141 (0.022) | 3.3 (1.6) |
| 4, RRT* | 10/10 | 1299 (93) | 0.675 (0.042) | 12.0 (2.9) |
| 4, RRT*-Smart | 10/10 | 1336 (193) | 0.825 (0.137) | 129.1 (13.4) |
| 4, MultiRRT 60 | 40/40 | 1107 (59) | 0.120 (0.019) | 0.3 (0.2) |

**Paper values for scenarios 1 and 2 (read by eye from Figs 13 to 15, central line = mean)** and **ratios of baseline mean to MultiRRT 60 mean**

| | F_L paper | F_S paper | F_T paper | F_S ratio mine [paper] | F_L ratio mine [paper] | F_T ratio mine [paper] |
|---|---|---|---|---|---|---|
| 1, RRT* | ~1330 | ~0.67 | ~3 | 4.8 [5.2] | 1.21 [1.16] | 6.6 [3.0] |
| 1, RRT*-Smart | ~1160 | ~0.85 | ~38 | 6.1 [6.5] | 1.04 [1.01] | 152 [38] |
| 1, MultiRRT | ~1150 | ~0.13 | <1 | | | |
| 2, RRT* | ~1290 | ~0.67 | ~3.5 | 6.3 [6.7] | 1.17 [1.23] | 5.8 [7.0] |
| 2, RRT*-Smart | ~1110 | ~0.76 | ~39 | 7.0 [7.6] | 1.06 [1.06] | 134 [78] |
| 2, MultiRRT | ~1050 | ~0.10 | ~0.5 | | | |

Scenarios 3 and 4 ratios (mine only): F_S 4.7 and 6.6 (scenario 3), 5.6 and 6.9 (scenario 4) times better than RRT* and RRT*-Smart.

**Success rate of MultiRRT** (exact tests are Fisher): scenario 1 at 60 deg 17/40 (42.5%), at 75 deg 36/40 (90%), p about 1e-5; scenario 2 at 60 deg 30/40, at 75 deg 33/40, p about 0.59 (not distinguishable); scenario 3 38/40; scenario 4 40/40; RRT* and RRT*-Smart 10/10 everywhere. The paper reports no failures.

## 2. Extension: maximum turning angle by gap width (MultiRRT, corridor map, 30 seeds per cell)

Map: two walls (thickness 40), lower gap centred at x = 700, upper gap at x = 300, start (80, 80), goals (120, 700), (500, 720), (880, 700); robot radius 10; step 50; 5000 iterations. Free corridor = gap width minus 20.

**Success (all three goals reached), successes out of 30**

| angle | 40 | 60 | 100 | 150 | 200 |
|---|---|---|---|---|---|
| 30 | 0 | 0 | 0 | 0 | 0 |
| 45 | 0 | 3 | 9 | 19 | 22 |
| 60 | 3 | 10 | 29 | 30 | 30 |
| 75 | 9 | 20 | 30 | 30 | 30 |

**Strict success (also requires the final path never to enter an obstacle)**

| angle | 40 | 60 | 100 | 150 | 200 |
|---|---|---|---|---|---|
| 30 | 0 | 0 | 0 | 0 | 0 |
| 45 | 0 | 3 | 6 | 11 | 15 |
| 60 | 2 | 8 | 18 | 26 | 18 |
| 75 | 6 | 15 | 21 | 27 | 23 |

**Median path length F_L (m), successful runs, normal definition**

| angle | 40 | 60 | 100 | 150 | 200 |
|---|---|---|---|---|---|
| 45 | - | 1629 | 1548 | 1482 | 1413 |
| 60 | 1645 | 1604 | 1551 | 1471 | 1381 |
| 75 | 1639 | 1601 | 1540 | 1480 | 1405 |
| RRT* (30/30 at every width) | 2000 | 2055 | 1941 | 1905 | 1801 |
| Shortest possible (geometry) | 1533 | 1500 | 1440 | 1368 | 1299 |

**Median smooth score F_S (rad), normal definition**

| angle | 40 | 60 | 100 | 150 | 200 |
|---|---|---|---|---|---|
| 45 | - | 0.166 | 0.166 | 0.200 | 0.205 |
| 60 | 0.135 | 0.148 | 0.168 | 0.179 | 0.185 |
| 75 | 0.146 | 0.170 | 0.169 | 0.182 | 0.184 |
| RRT* | 0.656 | 0.635 | 0.589 | 0.572 | 0.593 |

Cells with fewer than 10 successes (for example 60 deg at width 40, 45 deg at width 60) rest on very few runs. RRT* reaches the goals in 30 of 30 runs at every width, so the map is never blocked; its paths are not near-optimal (30% to 40% above the geometric minimum), so it is a baseline, not a bound. Under the strict definition RRT* succeeds in 24/30 (width 40) and 28/30 (width 60).

## 3. Path safety (check_paths.py; clearance = distance from the path to the nearest obstacle edge, negative = inside; robot radius 10)

- **MultiRRT raw tree paths and node-reduced paths:** never inside an obstacle and never closer than about 10 in any run (minimum clearance 10.0 to 12.2).
- **MultiRRT final (Bezier-smoothed) paths:**
  - corridor, 45/60/75 deg, widths 40 to 200: between 0 and 12 runs per cell enter an obstacle (for example 60 deg, width 100: 11 of 29; width 200: 12 of 30), by up to about 10 units (worst -9.5); most runs come closer than 10;
  - scenario 1: 2 of 17 (60 deg) and 1 of 36 (75 deg) enter an obstacle, by 0.6; 12 of 17 and 22 of 36 come closer than 10;
  - scenarios 2, 3, 4: none enter an obstacle; 6 of 30, 7 of 38 and 26 of 40 come closer than 10 (minimum clearance 5.4 to 7.9).
- **RRT*-Smart:** never closer than 10.0.
- **RRT*:** paths enter a wall in 6 of 30 runs (width 40), 2 of 30 (width 60) and 1 of 10 (scenario 1); clearance about -20 means the path goes through the middle of a wall. The released `is_intersect_rec` takes `np.linalg.norm` of the cross product, which removes its sign; this may be why some crossings are missed, but I have not tested it.
- The released `post_processing.py` builds each Bezier curve from segment midpoints and does not re-check the smoothed path (the paper's safe-zone construction is commented out there).

## 5. Smoothing ablation (smoothing_ablation.py; offline, on the saved node-reduced paths of all 468 successful MultiRRT runs)

Variants: **none** = node-reduced path; **released** = Bezier curves from segment midpoints (my re-implementation reproduces the saved final paths in 468 of 468 runs); **safezone** = my reading of the paper's construction (curve stays inside a circle whose radius is the distance to the nearest grown obstacle, capped at half a segment); **checked** = released curves shrunk until the robot-radius clearance holds (my own design). "inside" = path enters an obstacle; "margin" = path comes closer than the robot radius (10); "turn" = median over runs of the largest turning angle (degrees) in the path; ">limit" = runs whose largest turn exceeds the maximum turning angle used for planning. Medians are over runs; paths are sampled polylines (5 points per curve).

| category (runs) | variant | inside | margin | median F_L (m) | median F_S (rad) | turn | >limit |
|---|---|---|---|---|---|---|---|
| corridor 45 deg (53) | none | 0 | 0 | 1575 | 1.311 | 110.2 | 53 |
| | released | 18 | 38 | 1485 | 0.196 | 43.4 | 24 |
| | safezone | 0 | 0 | 1553 | 0.164 | 39.2 | 19 |
| | checked | 0 | 0 | 1511 | 0.180 | 43.4 | 24 |
| corridor 60 deg (102) | none | 0 | 0 | 1596 | 1.157 | 107.5 | 102 |
| | released | 30 | 71 | 1510 | 0.175 | 42.0 | 5 |
| | safezone | 0 | 0 | 1570 | 0.145 | 37.8 | 2 |
| | checked | 0 | 0 | 1527 | 0.164 | 42.0 | 7 |
| corridor 75 deg (119) | none | 0 | 0 | 1613 | 1.141 | 105.7 | 119 |
| | released | 27 | 70 | 1527 | 0.174 | 41.2 | 1 |
| | safezone | 0 | 0 | 1588 | 0.144 | 35.9 | 4 |
| | checked | 0 | 0 | 1537 | 0.166 | 41.3 | 7 |
| scenario 1, 60 deg (17) | none | 0 | 0 | 1150 | 0.903 | 116.4 | 17 |
| | released | 2 | 12 | 1100 | 0.141 | 47.4 | 1 |
| | safezone | 0 | 0 | 1130 | 0.116 | 47.6 | 4 |
| | checked | 0 | 0 | 1108 | 0.144 | 53.3 | 5 |
| scenario 1, 75 deg (36) | none | 0 | 0 | 1154 | 0.865 | 108.2 | 36 |
| | released | 1 | 22 | 1119 | 0.135 | 43.7 | 0 |
| | safezone | 0 | 0 | 1138 | 0.111 | 43.1 | 2 |
| | checked | 0 | 0 | 1121 | 0.138 | 51.7 | 11 |
| scenario 2, 60 deg (30) | none | 0 | 0 | 1089 | 0.651 | 86.7 | 30 |
| | released | 0 | 6 | 1070 | 0.102 | 32.0 | 3 |
| | safezone | 0 | 0 | 1079 | 0.086 | 28.6 | 7 |
| | checked | 0 | 0 | 1070 | 0.106 | 32.8 | 4 |
| scenario 2, 75 deg (33) | none | 0 | 0 | 1085 | 0.705 | 86.0 | 29 |
| | released | 0 | 6 | 1065 | 0.109 | 32.6 | 2 |
| | safezone | 0 | 0 | 1072 | 0.093 | 27.2 | 6 |
| | checked | 0 | 0 | 1065 | 0.109 | 33.5 | 4 |
| scenario 3, 60 deg (38) | none | 0 | 0 | 1079 | 0.941 | 105.8 | 38 |
| | released | 0 | 7 | 1041 | 0.140 | 38.5 | 0 |
| | safezone | 0 | 0 | 1061 | 0.118 | 38.1 | 3 |
| | checked | 0 | 0 | 1041 | 0.150 | 43.6 | 9 |
| scenario 4, 60 deg (40) | none | 0 | 0 | 1144 | 0.779 | 93.5 | 39 |
| | released | 0 | 26 | 1114 | 0.120 | 32.8 | 2 |
| | safezone | 0 | 0 | 1137 | 0.097 | 30.1 | 1 |
| | checked | 0 | 0 | 1114 | 0.127 | 40.2 | 14 |

What this shows (all measured on my runs):
- The node-reduced paths are safe but they break the turning-angle limit in every corridor run (median largest turn 106 to 110 degrees against limits of 45 to 75). The released node reduction checks collisions only; the paper says it also checks the angle constraint.
- The released smoothing (midpoints) makes paths enter obstacles in 75 of 274 corridor runs (27%) and come within the robot radius in 179 of 274 (65%).
- The paper-style safe-zone smoothing and the checked variant keep every path clear: 0 of 468 runs enter an obstacle or come within the robot radius. Safe-zone paths are about 4% longer than the released ones in the corridor (for example 1570 against 1510 m at 60 degrees) and 1% to 3% longer in scenarios 1 to 4, and their smooth score is not worse (0.145 against 0.175 at 60 degrees).
- Smoothing lowers the largest turn to a median of 27 to 53 degrees in all variants, but some runs still exceed the planning limit, most at 45 degrees (24 of 53 for the released method).
- Because safe-zone smoothing never rejects a run, the plain success rates in section 2 also hold for MultiRRT with safe-zone smoothing; the strict table applies only to the released smoothing.
- Caveats: the safe-zone variant is my reading of the paper (with my half-segment cap); the checks use sampled polylines, not the analytic curves.
- (The line "372 successful runs were skipped" printed by the script means 372 failed runs, which have no node-reduced path; all 468 successful runs were analysed.)

## 6. Search budget: the same grid with 20000 iterations instead of 5000 (same seeds 100 to 129, 30 per cell)

Command: `python run_experiments.py --scenario corridor --gap W --method multirrt --angle A --seeds 100-129 --max-iter 20000` for every cell, then `python analyze_extension.py --iters 20000`. Plain success definition (all three goals reached).

**Successes out of 30 with 20000 iterations (5000-iteration value in brackets)**

| angle | 40 | 60 | 100 | 150 | 200 |
|---|---|---|---|---|---|
| 30 | 0 [0] | 0 [0] | 2 [0] | 4 [0] | 8 [0] |
| 45 | 3 [0] | 13 [3] | 29 [9] | 30 [19] | 30 [22] |
| 60 | 13 [3] | 26 [10] | 30 [29] | 30 [30] | 30 [30] |
| 75 | 23 [9] | 30 [20] | 30 [30] | 30 [30] | 30 [30] |

95% intervals for the 30 degree cells with successes: width 100 0.07 (0.02 to 0.21), width 150 0.13 (0.05 to 0.30), width 200 0.27 (0.14 to 0.44).

**Median path length F_L (m), 20000 iterations**

| angle | 40 | 60 | 100 | 150 | 200 |
|---|---|---|---|---|---|
| 30 | - | - | 1557 | 1494 | 1445 |
| 45 | 1594 | 1604 | 1537 | 1484 | 1412 |
| 60 | 1636 | 1605 | 1552 | 1471 | 1381 |
| 75 | 1631 | 1604 | 1540 | 1480 | 1405 |

**Median smooth score F_S (rad), 20000 iterations**

| angle | 40 | 60 | 100 | 150 | 200 |
|---|---|---|---|---|---|
| 30 | - | - | 0.150 | 0.190 | 0.210 |
| 45 | 0.129 | 0.166 | 0.188 | 0.193 | 0.201 |
| 60 | 0.146 | 0.161 | 0.168 | 0.179 | 0.185 |
| 75 | 0.133 | 0.168 | 0.169 | 0.182 | 0.184 |

What this shows:
- With four times the iterations, success rises in almost every cell that was not already at 30 of 30. A 30 degree path exists on this map at gap widths 100, 150 and 200 (2, 4 and 8 successes of 30); at widths 40 and 60 there are still no successes, so I cannot say whether a 30 degree path exists there.
- So the 5000-iteration table mostly measures how hard the search is, not whether a path exists: a smaller maximum turning angle and a narrower gap need more iterations. The ordering of the cells is the same at both budgets (success rises with angle and with gap width).
- Path length and smooth score of the successful runs hardly depend on the angle at the larger budget (for example median F_L 1445, 1412, 1381 and 1405 m at width 200 for 30, 45, 60 and 75 degrees).
- The 20000-iteration runs use the same seeds, so a run that succeeded within 5000 iterations should give the same path; new successes come from runs that had failed. I did not check this one by one.
- Not done: strict (clearance) success and the smoothing ablation for the 20000-iteration runs.

## 4. Limitations to state in the paper
- Baselines: 10 runs each; paper values read by eye from small figures.
- MultiRRT statistics are conditional on success.
- Every corridor cell uses the same 30 seeds, so cells are not independent; the widths were chosen after a 10-seed pilot.
- My machine is about 6 to 14 times slower than the authors', so only time ratios and rankings are compared. RRT*-Smart ran two at a time; scenario 3 and 4 fast runs ran while another job was running.
- With 5000 iterations 30 degrees never succeeded; with 20000 iterations it succeeds at gap widths 100 to 200 (not at 40 and 60), so a 30 degree path exists there.
- The cause of the wall crossings by RRT* and of the smoothing violations has not been tested.

# MultiRRT capstone: reproduce and extend (Khuat et al., IEEE TVT 2025)

**Student:** Anum Shahzad | **Track:** A (reproduce and extend) | **Python skills profile:** [add link here]

Benchmark paper: T. H. Khuat et al., "Multi-goal rapidly exploring random tree with safety and dynamic constraints for UAV cooperative path planning", IEEE Trans. Veh. Technol., vol. 74, no. 9, 2025 (doi:10.1109/TVT.2025.3560658). The paper's released code (MIT licence) is in `original_code/` (see `NOTES.md`).

## Documents
- Final paper (IEEE format, 5 to 6 pages): [paper/](paper/) (PDF and LaTeX source) <!-- add the PDF file name once uploaded, e.g. [paper/final_paper.pdf](paper/final_paper.pdf) -->
- Presentation slides: [presentation/](presentation/) <!-- upload multirrt-presentation-6-slides.pptx here, or delete this line -->
- All final numbers in one place: [RESULTS_SUMMARY.md](RESULTS_SUMMARY.md)
- Proposal: [PROPOSAL.md](PROPOSAL.md)
- Checkpoint (reproduction of Figs 13 to 15, scenarios 1 and 2): [CHECKPOINT.md](CHECKPOINT.md)

## What was done
**Reproduction.** MultiRRT, RRT* and RRT*-Smart on the paper's scenarios 1 to 4 (10 seeded runs per baseline, 40 for MultiRRT). The smoothness advantage and the speed ranking reproduce. MultiRRT fails on many runs with the code's 60 degree turning limit (scenario 1: 17 of 40; 36 of 40 at the paper's 75 degrees), which the paper does not report. Absolute times differ because my computer is slower; only ratios and rankings are compared.

**Extension.** A two-wall corridor map. MultiRRT's maximum turning angle (30, 45, 60, 75 degrees) is crossed with the gap width (40, 60, 100, 150, 200), 30 seeded runs per cell, with a second search budget (20000 iterations instead of 5000) to separate difficulty from impossibility. I also measured how close the smoothed paths come to obstacles and compared four smoothing variants offline.

## Key results (all from my own runs; details in `RESULTS_SUMMARY.md`)
| | Paper | My runs |
|---|---|---|
| MultiRRT smoothness vs RRT* and RRT*-Smart | about 5 to 8 times (read by eye) | 4.7 to 7.0 times (4 scenarios) |
| MultiRRT runs reaching all goals, 60 degrees (scenarios 1 to 4) | no failures mentioned | 17/40, 30/40, 38/40, 40/40 |
| Same, 75 degrees (scenarios 1 and 2) | | 36/40 and 33/40 |
| Corridor, 30 degrees, 5000 iterations | not tested | 0 of 30 in every cell |
| Corridor, 30 degrees, 20000 iterations | not tested | 2, 4, 8 of 30 at gap widths 100, 150, 200 |
| Released smoothing: paths entering a wall (corridor) | not tested | 75 of 274 (27%) |
| Safe-zone smoothing | proved safe | 0 of 468 paths inside or within the robot radius, about 4% longer |

**Limitations.** One map layout; baselines have 10 runs; paper values were read by eye from its figures; corridor cells share the same seeds; statistics use successful runs only. More in the paper and in `RESULTS_SUMMARY.md`.

## How to reproduce
```
python -m pip install numpy scipy matplotlib
```
Reproduction (repeat for `--scenario 2`, `3`, `4`; add `--angle 75` to change MultiRRT's maximum turning angle):
```
python run_experiments.py --scenario 1 --method multirrt --seeds 0-39
python run_experiments.py --scenario 1 --method rrtstar --seeds 0-9
python run_experiments.py --scenario 1 --method rrtsmart --seeds 0-9
python analyze_results.py
```
Extension (corridor; repeat for each width `--gap` in 40 60 100 150 200 and each `--angle` in 30 45 60 75, seeds 100 to 129):
```
python run_experiments.py --scenario corridor --gap 100 --method multirrt --angle 60 --seeds 100-129
python run_experiments.py --scenario corridor --gap 100 --method rrtstar --seeds 100-129
python run_experiments.py --scenario corridor --gap 100 --method multirrt --angle 60 --seeds 100-129 --max-iter 20000
python analyze_extension.py                      # success tables and figures
python analyze_extension.py --iters 20000        # larger search budget
python check_paths.py                            # path clearance to obstacles
python smoothing_ablation.py                     # smoothing variants (offline)
python corridor_map.py                           # shortest possible path (geometry)
```
Live demo (one MultiRRT run on the corridor; `--saved` loads a saved run, `--gallery` makes the example figure):
```
python demo_corridor.py --gap 100 --angle 60 --seed 100
```
Every run is seeded; failed runs are recorded and never retried. RRT*-Smart takes about 8 to 9 minutes per run on my computer.

## Contents
- `run_experiments.py`: seeded batch runner for the three planners (uses the released planners).
- `analyze_results.py`: scenario tables, ratios to the paper and figures.
- `corridor_map.py`: the corridor map and the shortest-path reference.
- `analyze_extension.py`: corridor success tables with 95% intervals, medians and figures.
- `check_paths.py`: distance of each path to the obstacles.
- `smoothing_ablation.py`: four smoothing variants on the saved paths.
- `demo_corridor.py`: live demo and example figure.
- `original_code/`: the paper's released code, unchanged.
- `results/raw/` (one CSV row per run), `results/paths/` (saved paths), `results/figures/`, `results/summary.csv`, `results/smoothing_ablation.csv`, `results/path_clearance.csv`: outputs.

Software: Python 3.14, NumPy 2.4.4, SciPy 1.17.1, Matplotlib 3.11.2, Windows.

## Use of LLMs
Claude (Anthropic) helped me write the run and analysis scripts and helped draft and edit the paper and the slides. I chose the research question and the experiments, ran all the code on my own computer, and checked the numbers against my outputs. All results come from my own runs of the code; the paper's values were read by eye from its figures. 

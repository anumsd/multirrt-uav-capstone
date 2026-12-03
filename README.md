# MultiRRT capstone: reproduce and extend (Khuat et al., IEEE TVT 2025)

**Student:** Anum Shahzad | **Track:** A (research) | **Python skills profile:** [add link here]

- Proposal: [PROPOSAL.md](PROPOSAL.md)
- Checkpoint results (reproduction of Figs 13 to 15, scenarios 1 and 2): [CHECKPOINT.md](CHECKPOINT.md)

## Status
- Reproduction of the paper's scenarios 1 and 2 is done; tables, claim checks and limitations are in `CHECKPOINT.md`.
- Next: the extension (maximum turning angle by narrow-passage width), then the paper.

## How to reproduce
The paper's released code is in `original_code/` (see `NOTES.md`; MIT licence). From the repo root:
```
python -m pip install numpy scipy matplotlib
python run_experiments.py --scenario 1 --method multirrt --seeds 0-39
python run_experiments.py --scenario 1 --method rrtstar --seeds 0-9
python run_experiments.py --scenario 1 --method rrtsmart --seeds 0-9
python analyze_results.py
```
Repeat with `--scenario 2`. Use `--angle 75` to change MultiRRT's maximum turning angle (degrees). Every run is seeded; failed runs are recorded and never retried. RRT*-Smart takes about 8 to 9 minutes per run on my computer.

## Contents
- `run_experiments.py`: seeded batch runner for MultiRRT, RRT* and RRT*-Smart (uses the released planners).
- `analyze_results.py`: tables, ratios and figures.
- `results/raw/`, `results/paths/`, `results/figures/`, `results/summary.csv`: outputs.

## Use of LLMs
Claude (Anthropic) helped with writing the run and analysis scripts and with editing. All numbers come from my own runs of that code. <!-- edit this line so it states what you did yourself -->

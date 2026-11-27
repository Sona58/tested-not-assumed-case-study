# Tested Not Assumed — code, data and validation materials

[![DOI](https://zenodo.org/badge/1343017326.svg)](https://doi.org/10.5281/zenodo.22059921)

Code to reproduce every computed result in *"Tested Not Assumed: Evaluating Quantum-Advantage Claims in
Creative AI"*, plus the materials for the taxonomy-validation (inter-rater reliability) study.

## Case Study I — constraint-satisfaction search (Grover vs. random sampling vs. backtracking)
| File | Purpose |
|---|---|
| `corpus.py` | Canonical theka corpus (9 taals, Lipiczky 1985) and the bol-to-bol transition matrix |
| `csp_case_study.py` | d = 5 case: N, K, Grover iteration count, randomized backtracking over 50 seeds |
| `csp_scaling.py` | d = 3…8: exact state-vector Grover simulation (oracle + diffusion), cost normalization, backtracking over 50 seeds. The d = 5 row reproduces `csp_case_study.py`. Writes `results/csp_scaling.json` |

## Case Study II — Max-Cut on the Raga Yaman consonance graph
| File | Purpose |
|---|---|
| `raga_consonance.py` | Seven-note graph; edge weights = Euler's (1739) gradus suavitatis |
| `maxcut_classical.py` | Exact optimum, uniform-random baseline, simulated annealing (50 seeds), equal-budget sweep vs. random search |
| `raga_maxcut_test.py` | QAOA (p = 1, 2, 3), 20 seeded trials (master seed 42): expected-cut ratio, probability of sampling an optimal partition, circuit-evaluation (training) cost. Writes `results/qaoa_summary.json` |

## Figures
`make_figures.py` draws the manuscript figures from the actual instances and `results/*.json`.

## Taxonomy validation (`validation/`)
Automated, human-free validation: `validation/CODEBOOK.md` (specification), `validation/auto/` (deterministic coder,
corpus builder, robustness analyses; see its README), `validation/irr_analysis.py` (Krippendorff's alpha and Cohen's
kappa with bootstrap CIs, tested against Krippendorff's published example; used to compare coder specifications).
`SYNTHETIC_demo_ratings.csv` is synthetic data for testing `irr_analysis.py` only.

## Running
```
pip install -r requirements.txt
python csp_case_study.py
python csp_scaling.py
python maxcut_classical.py
python raga_maxcut_test.py        # about 40-60 s
python make_figures.py
python validation/irr_analysis.py validation/SYNTHETIC_demo_ratings.csv
cd validation/auto && python run_all.py --demo      # offline smoke test
cd validation/auto && python run_all.py             # full corpus run (needs internet)
```
All stochastic components use fixed seeds. Reported results were produced with Python 3.12 on Linux with the
versions in `requirements.txt`; tiny floating-point differences are possible on other platforms.

## Cost unit used for all comparisons
Classical: one elementary check (a transition check, or one evaluation of the cut objective).
Grover: one oracle call counts as *d* elementary checks (it checks d-1 transitions and the end condition).
QAOA: one circuit evaluation = 2048 shots, counted together with all optimization (training) evaluations.

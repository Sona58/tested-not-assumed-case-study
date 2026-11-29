# Tested Not Assumed — code, data and validation materials

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.22059921.svg)](https://doi.org/10.5281/zenodo.22059921)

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
| `maxcut_multi.py`, `analyze_multi.py` | Case Study II on 15 instances (six ragas, eight seeded note subsets of 8-11 notes, all 12 swaras): classical costs, QAOA quality, probability of sampling an optimum, training cost; resumable (`--max-seconds`). Writes `results/maxcut_multi.json` and `results/maxcut_multi_summary.csv` |
| `raga_maxcut_test.py` | QAOA (p = 1, 2, 3), 20 seeded trials (master seed 42): expected-cut ratio, probability of sampling an optimal partition, circuit-evaluation (training) cost. Writes `results/qaoa_summary.json` |

## Figures
`make_figures.py` draws the manuscript figures from the actual instances and `results/*.json`; `fig_multi.png` (15-instance figure) is drawn from `results/maxcut_multi_summary.csv`.

## Taxonomy validation (`validation/`)
Automated, human-free validation: `validation/CODEBOOK.md` (specification), `validation/auto/` (deterministic coder,
corpus builder, robustness analyses; see its README), `validation/irr_analysis.py` (Krippendorff's alpha and Cohen's
kappa with bootstrap CIs, tested against Krippendorff's published example; used to compare coder specifications).
`SYNTHETIC_demo_ratings.csv` is synthetic data for testing `irr_analysis.py` only.
`validation/auto/results_run1/` holds the outputs of the corpus run reported in the paper; `validation/auto/audit_*.csv` is the
authors' audit of the coder's decisions (the only human-judgement step; labels are public).

## Running
```
pip install -r requirements.txt
python csp_case_study.py
python csp_scaling.py
python maxcut_classical.py
python raga_maxcut_test.py        # about 40-60 s
python make_figures.py
python maxcut_multi.py --max-seconds 250   # repeat until 'all instances done' (about 20 min total); then: python analyze_multi.py
python validation/irr_analysis.py validation/SYNTHETIC_demo_ratings.csv
cd validation/auto && python run_all.py --demo      # offline smoke test
cd validation/auto && python run_all.py             # full corpus run (needs internet)
```
All stochastic components use fixed seeds. Reported results were produced with Python 3.12 on Linux with the
versions in `requirements.txt`. The classical results are identical on Windows (Python 3.12.16). QAOA is identical at depth 1 but
diverges slightly at depths 2 and 3 on another platform (COBYLA is sensitive to floating-point differences); the paired
per-trial results for both platforms are in `results/crossplatform_qaoa.csv` and are discussed in the paper.

## Cost unit used for all comparisons
Classical: one elementary check (a transition check, or one evaluation of the cut objective).
Grover: one oracle call counts as *d* elementary checks (it checks d-1 transitions and the end condition).
QAOA: one circuit evaluation = 2048 shots, counted together with all optimization (training) evaluations.

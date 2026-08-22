# Tested Not Assumed — Case Study Code and Data
[![DOI](https://zenodo.org/badge/1343017326.svg)](https://doi.org/10.5281/zenodo.22059921)

Code to reproduce the two worked case studies in *"Tested Not Assumed: Evaluating
Quantum-Advantage Claims in Creative AI"* (Tables 1 and 2).

## Contents

- `corpus.py` — canonical theka corpus (9 taals, Lipiczky 1985) and the
  bol-to-bol transition/cost matrix used to define the constraint-satisfaction
  problem in Case Study I.
- `csp_case_study.py` — **Case Study I**. Builds the d=5 bol-sequence search
  space (N=3125, K=81 valid sequences), runs the exact Grover iteration-count
  formula and an oracle/diffusion accounting, classical random sampling, and
  classical backtracking search (mean over 50 random symbol orderings, fixed
  seeds 0–49). Reproduces Table 1 exactly.
- `raga_consonance.py` — builds the seven-note consonance graph for Raga
  Yaman using just-intonation ratios and Euler's (1739) gradus suavitatis as
  edge weights.
- `raga_maxcut_test.py` — **Case Study II**. Brute-force exact Max-Cut optimum,
  classical simulated annealing, and QAOA (via Qiskit) at circuit depths
  p=1,2,3. QAOA is run across 20 independently seeded trials per depth
  (master seed = 42, fully reproducible) and reported as mean ± standard
  deviation. Reproduces Table 2 exactly.

## Requirements

```
numpy
sympy
qiskit==1.0.2
qiskit-aer==0.13.3
qiskit-algorithms==0.3.0
qiskit-optimization==0.6.1
```

Install with:
```
pip install -r requirements.txt
```

## Reproducing the results

```
python3 csp_case_study.py        # ~instant — reproduces Table 1
python3 raga_maxcut_test.py      # ~40 seconds — reproduces Table 2
```

Both scripts are fully seeded and deterministic: running them again will
reproduce the exact numbers reported in the manuscript.

## Notes on methodology

- Case Study I's classical backtracking search is averaged over 50 fixed
  random symbol orderings (seeds 0–49) to report a representative mean and
  range, since the search order affects how quickly a valid sequence is found.
- Case Study II's QAOA results are averaged over 20 fixed random seeds per
  circuit depth for the same reason — QAOA's initial parameters and the
  sampler's shot noise are both stochastic, so a single unseeded run is not
  representative on its own.
- The bol-to-bol transition data in `corpus.py` is derived from the canonical
  theka patterns for 9 standard taals, as documented in Lipiczky (1985).

## Citation

If you use this code, please cite the accompanying paper:

> Sonali Chawla, Urvashi Kumari, Dinesh Rai. "Tested Not Assumed: Evaluating Quantum-Advantage Claims in
> Creative AI." *Journal of Experimental & Theoretical Artificial
> Intelligence* (forthcoming).

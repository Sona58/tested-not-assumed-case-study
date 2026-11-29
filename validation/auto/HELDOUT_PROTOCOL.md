# Held-out test of coder v1.2: protocol (to be deposited with a time stamp BEFORE the held-out corpus is retrieved)

## Why a held-out test
Coder v1.2 was derived from the audit of corpus run 1 (the errors we found there). It therefore cannot be evaluated on
run 1. It is evaluated on papers that were not retrieved in run 1. v1.1 stays frozen; v1.2 is frozen at the moment of
this deposit (files `lexicon_v12.py`, `coder_v12.py`, `latex_source.py`, `metamorphic_tests.py`, `run_heldout.py`).

## What is measured, and where ground truth comes from (no human labelling)
| Criterion | Measure | Ground truth | Pre-specified threshold |
|---|---|---|---|
| C1 verification | share of invariance tests passed on real held-out sentences (whitespace, case, hyphenation, synonym, position) | expected outcome fixed by construction | >= 95% |
| C2 convergent validity | weighted Cohen's kappa between text-based evidence score and table-based structural evidence score | two different feature sources of the same paper (running text vs. results tables in the LaTeX source) | >= 0.60, with at least 15 papers that have a parsed table |
| C3 stability | Krippendorff's alpha across ten specifications, for comparative language and evidence | n/a | >= 0.80 for both |
| C4 topic gate | share of papers with >= 3 creative-domain terms per 1000 words (1 and 5 as sensitivity) | full text | reported only |

The negation, citation, background and disclaimer metamorphic tests are reported as verification of the rule changes
(they are not independent of v1.2's design). Prevalence of claim slippage is not interpreted.

## Fixed in advance
Query and screening: `build_corpus_heldout.py` (seed 2027, at most 60 papers, run-1 records excluded). Gate threshold: 3 per
1000 words. All thresholds above. If a criterion fails, it is reported as failed; no rule is changed and the test repeated
on the same papers. A later revision (v1.3) would need a new held-out corpus.

## Steps
1. Deposit this protocol and the v1.2 files on Zenodo/OSF; note DOI and date.
2. `python build_corpus_heldout.py --out corpus_heldout --exclude results_run1/manifest.csv`
3. `python fetch_fulltext.py --corpus corpus_heldout` then `python fetch_source.py --corpus corpus_heldout`
4. `python run_heldout.py --corpus corpus_heldout --out results_heldout`

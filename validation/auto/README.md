# Automated, reproducible claim coder

    pip install -r ../../requirements.txt
    python run_all.py --demo      # offline smoke test on synthetic documents (not results)
    python run_all.py             # full run: retrieves arXiv papers, extracts text, codes, robustness analyses

Outputs (written to the current folder): `auto_validation_report.txt` (the numbers for the paper), `auto_audit_trace.jsonl` (the sentence behind every decision), `auto_coding_summary.csv`, `auto_specification_ratings.csv`, `auto_jackknife.csv`, and `corpus/` (manifest, recall check, full-text log with SHA-256 of every PDF, raw API pages).

| File | Role |
|---|---|
| `lexicon.py` | all patterns, version-stamped (v1.1) |
| `coder.py` | deterministic coder (language, evidence, primary category, slippage) |
| `synthetic_controls.py` | factorial implementation test (55 documents with known codes) |
| `build_corpus.py`, `fetch_fulltext.py` | corpus construction and text extraction |
| `robustness.py` | 10-specification stability analysis and lexicon jackknife |
| `seed_papers.csv`, `expected_exclusions.csv`, `extra_sources.csv` | recall check, negative controls, supplementary sources |

## Version 1.2 and the held-out test (new)
v1.1 (`lexicon.py`, `coder.py`) is frozen exactly as pre-registered for run 1. v1.2 was derived from the audit of run 1 and must be tested on papers that were not in run 1.

| File | Role |
|---|---|
| `lexicon_v12.py`, `coder_v12.py` | proposed v1.2 rules and coder (own-work requirement, disclaimer/negation filters for both variables, named baselines in explicit claims, garbled-sentence filter, domain-density gate) |
| `latex_source.py`, `fetch_source.py` | parse arXiv LaTeX sources into section zones and tables; table-based "structural evidence" (independent feature source) |
| `metamorphic_tests.py` | metamorphic verification on real sentences (expected outcomes fixed by construction); `metamorphic_results.csv` holds the run-1 results |
| `build_corpus_heldout.py` | held-out corpus: wider query, run-1 records excluded, seed 2027 |
| `run_heldout.py` | evaluates v1.2 against the pre-specified criteria C1-C4 (never changes a threshold) |
| `selftest_heldout.py` | plumbing test on a synthetic corpus (not results) |
| `HELDOUT_PROTOCOL.md` | the protocol to deposit with a time stamp BEFORE the held-out run |
| `audit_*.csv` | the authors' audit of run 1 (the only human-judgement step; labels are public) |

## Results stored in the repository
| Folder | Content |
|---|---|
| `results_run1/` | corpus run 1 (coder v1.1): codes, audit trail, specifications, jackknife |
| `results_heldout_run/` | held-out run of v1.2 (protocol first); read `ANALYSIS_NOTES.md` |

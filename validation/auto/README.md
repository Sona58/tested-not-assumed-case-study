# Automated, reproducible claim coder

    pip install -r ../../requirements.txt
    python run_all.py --demo      # offline smoke test on synthetic documents (not results)
    python run_all.py             # full run: retrieves arXiv papers, extracts text, codes, robustness analyses

Outputs (written to the current folder): `auto_validation_report.txt` (the numbers for the paper),
`auto_audit_trace.jsonl` (the sentence behind every decision), `auto_coding_summary.csv`,
`auto_specification_ratings.csv`, `auto_jackknife.csv`, and `corpus/` (manifest, recall check, full-text log with
SHA-256 of every PDF, raw API pages).

| File | Role |
|---|---|
| `lexicon.py` | all patterns, version-stamped (v1.1) |
| `coder.py` | deterministic coder (language, evidence, primary category, slippage) |
| `synthetic_controls.py` | factorial implementation test (55 documents with known codes) |
| `build_corpus.py`, `fetch_fulltext.py` | corpus construction and text extraction |
| `robustness.py` | 10-specification stability analysis and lexicon jackknife |
| `seed_papers.csv`, `expected_exclusions.csv`, `extra_sources.csv` | recall check, negative controls, supplementary sources |

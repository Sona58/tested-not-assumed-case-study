# Held-out run of coder v1.2 (protocol deposited first)

Protocol and v1.2 files were deposited as Zenodo version https://doi.org/10.5281/zenodo.24663886 (published 29 Nov 2026) BEFORE this run.
Run on Windows, Python 3.12.16, 29 Nov 2026 or later, with `build_corpus_heldout.py`, `fetch_fulltext.py`, `fetch_source.py`, `run_heldout.py`.

* `report.txt` - output of `run_heldout.py` (criteria C1-C4)
* `coding_v12.csv`, `audit_trace_v12.jsonl`, `audit_trace_v11.jsonl` - codes and the sentence behind every decision (30 gated papers)
* `specification_ratings_v12.csv`, `metamorphic_results.csv` - stability analysis and metamorphic tests
* `manifest.csv`, `fulltext_log.csv`, `source_log.csv`, `win_e_*.txt` - corpus, extraction logs and console logs
* `sample_titles_and_gate.csv` - the 60 sampled papers and whether each passed the topic gate
* `ANALYSIS_NOTES.md` - what the run showed, including failures of the test design (read this first)

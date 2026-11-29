# Corpus run 1 (pre-registered lexicon v1.1)

Run on Windows, Python 3.12.16 (see win_python_version.txt, win_pip_freeze.txt), November 2026, with `python run_all.py`.
Lexicon v1.1 was deposited before this run: https://doi.org/10.5281/zenodo.24579225

* `auto_validation_report.txt` - the numbers reported in Section 7 of the paper
* `auto_audit_trace.jsonl` - every coder decision with the sentence that triggered it
* `auto_coding_summary.csv`, `auto_specification_ratings.csv`, `auto_jackknife.csv` - codes, 10 specifications, jackknife
* `manifest.csv`, `recall_check.csv`, `fulltext_log.csv` - corpus flow, recall check, text extraction log (SHA-256 of PDFs)
* `win_out_6_corpus_run.txt` - console log (the "Ignoring wrong pointing object" lines are harmless pypdf warnings)

The authors' audit of the coder's decisions is in `../audit_language_triggers.csv`, `../audit_evidence_triggers.csv` and
`../audit_topic_offtopic.csv`. It is the only step that uses human judgement; the labels are published so that anyone can check them.

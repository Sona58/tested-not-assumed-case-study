# Changelog

## v6 (fixes found by the Windows smoke test)
- `validation/auto/selftest_heldout.py`: the synthetic-corpus writer kept the last CSV file open (a `csv.DictWriter(open(...))`
  reference), so deleting the temporary folder failed on Windows (WinError 32) after the test had printed its results.
  All files are now opened with `with`, cleanup cannot hide the result, and the full output is printed.
- `validation/auto/fetch_source.py`, `maxcut_multi.py`, `csp_scaling.py`: `json.dump(..., open(...))` replaced by `with open(...)`
  (no behaviour change).
- **No change** to any rule or analysis file: `lexicon.py`, `coder.py`, `lexicon_v12.py`, `coder_v12.py`, `latex_source.py`,
  `metamorphic_tests.py`, `run_heldout.py`, `build_corpus_heldout.py`, `HELDOUT_PROTOCOL.md` are identical to v5.
  SHA-256 (first 16 hex digits): lexicon.py cf4becb449931885, coder.py 8a9aacee2287393a, lexicon_v12.py 68017c2847da8d32,
  coder_v12.py 6275845f88e65255, latex_source.py 8f90c6dee43e0d10, metamorphic_tests.py 2d7871813d551e5a,
  run_heldout.py 2374dab9faaf3aa2, build_corpus_heldout.py 0e0996c75f105af1, HELDOUT_PROTOCOL.md 4eb50715d40a7655.
- Windows (Python 3.12.16) reproduced the Linux metamorphic results exactly (46 language and 22 evidence sentences; invariance
  tests 223/223 for v1.1 and 158/158 for v1.2).

## v5
- 15-instance Case Study II, coder v1.2 (proposed), LaTeX-source parser, metamorphic tests, held-out protocol and evaluator.

# Held-out run: analysis notes (post hoc reading; the pre-specified criteria are in report.txt and were applied unchanged)

## Pre-specified criteria
C1 verification PASS (236 of 237 invariance tests = 99.6%). C2 convergent validity NOT EVALUABLE (13 papers with a parsed table, fewer than the 15 required; the table-based score was 0 for all 13, so the 85% exact agreement and kappa 0.00 are not informative). C3 stability PASS (alpha 0.946 for language, 1.000 for evidence, 1.000 for category; evidence had almost no variation: 3 of 30 papers scored above 0). C4: 30 of 60 papers passed the topic gate (40 at >= 1, 22 at >= 5).

## The sample was not about creative AI (a failure of the test design, not of the run)
The 30 gated papers are mostly quantum game theory and foundations ("magic pentagram game", XOR games, Bell games, Nash equilibrium, pebble games).
The held-out query contained `abs:game` and the topic gate's creative-domain terms contained `game(s)`; nonlocal games are a large physics literature.
By title, one of the 30 (2005.10327, a quantum procedure for map generation) concerns creative generation. The wider query also excluded all 155 records of run 1, which had probably already collected most papers on music and creative AI. Consequently C1 and C3 describe the coder's behaviour on quantum-games papers.
Per the protocol, no rule was changed and the test was not repeated on these papers.

## Reading of the 8 papers with comparative language (exploratory; not pre-specified)
In all 8, the flagged sentence is the authors' statement about their own result (for example "our method ... quadratically outperforming classical Monte Carlo", "our results reveal a quantum advantage"). So the own-work filter behaved as designed on new text, but these are theory papers: their advantage claims rest on proofs, which the evidence variable does not detect, so the "slippage" flags (8 broad, 2 strict) are not meaningful here.

## Implementation findings (to be fixed in a new version; NOT applied to this analysis)
1. `[CITE]` token: `latex_source.py` replaces citations by `[CITE]`, but the cite_marker patterns in the lexicons match `[12]`, "et al." and (Author year), not `[CITE]`.
   For papers parsed from LaTeX source the citation exclusion was inactive (13 of 88 held-out v1.1 language trigger sentences contain the token). Whether sentences that contain a citation AND state an own result (for example "our results outperform [CITE]") should be excluded is a separate design question.
2. Sentence splitting: the abbreviation protection (`e.g.`, `i.e.`, `et al.`, `Fig.`) is case-sensitive, so all-caps text splits differently (1 of 69 upper-case tests failed).
3. Metamorphic harness: two failures (citation and disclaimer tests, one sentence) come from a garbled PDF title/author block that was truncated in the trace, so the test marker landed in another sentence fragment.
4. `fetch_fulltext.py`: one PDF (2207.09356) failed with UnicodeEncodeError (lone surrogate characters); its LaTeX source was used. Fixed in v7 (`errors="replace"`); not a rule change.
5. Known limitation: the evidence variable has no notion of proof-based evidence, and the "game" terms make the topic gate unsuitable for a corpus that contains quantum games.

## What a valid test needs
A corrected topic definition (no "game"), fixes 1-2, a new pre-registered protocol (v1.3), and papers that were not retrieved in run 1 or in this run, preferably published after the deposit date.

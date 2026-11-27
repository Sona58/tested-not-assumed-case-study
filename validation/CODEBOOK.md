# Coding manual: claim categories and claim-evidence alignment

Unit of analysis: one published paper on quantum computing for creative AI (music, art, text, games, design).
Code **only** what the paper itself says and shows (title, abstract, introduction claims, methods, results,
conclusions). Do not use your knowledge of later work or of the authors' intentions.

## Variable 1 — `primary_category` (1–5, nominal)
The type of claim that the paper's *evidence* mainly supports (the paper's central contribution as demonstrated,
not as advertised). Choose exactly one.

| Code | Category | Choose it when the paper mainly... | Evidence that is required |
|---|---|---|---|
| 1 | Feasibility | shows a creative task can be formulated for a quantum primitive (QUBO, oracle, ansatz, circuit) | A correct formulation / mapping |
| 2 | First demonstration | builds and runs a quantum system for the task and reports its output | A working implementation and its reported output (simulator or hardware) |
| 3 | Tooling / infrastructure | releases a reusable framework, library or workflow | The tool is available and shown to work as described |
| 4 | Aesthetic / process framing | proposes a quantum mechanism as a distinctive creative process or conceptual lens | A coherent rationale; no performance comparison needed |
| 5 | Comparative performance | evaluates whether a quantum method matches or beats a classical method | A comparison against a competitive classical baseline (see Variable 3) |

Categories 1–3 describe increasing implementation maturity; 4 is a different kind of claim (interpretive); 5 is the
only category that carries a comparative evidence requirement. Categories are **not** a ranking of merit.
Decision rule for mixed papers: choose the category that describes most of the paper's results section; if the
paper reports a comparison against a classical method, choose 5 only if the comparison is a main result.

## Variable 2 — `comparative_language` (0–2, ordinal)
How strongly the paper (title, abstract, introduction, conclusions) *asserts or implies* that the quantum
method is better than, or matches, classical methods.
* 0 = no comparative or advantage language
* 1 = implied or suggestive ("leverages quantum speed-up", "benefits from quantum parallelism",
  "quantum advantage" used as motivation or as a property of the algorithm in general)
* 2 = explicit claim for this task ("outperforms", "faster than", "achieves speed-up over classical ...")

## Variable 3 — `comparative_evidence` (0–3, ordinal)
The strongest evidence the paper itself provides for a quantum-vs-classical comparison **on its own task**.
* 0 = none
* 1 = only a general complexity argument (e.g. Grover's √N), or a comparison against a random/naive baseline
* 2 = comparison against a competitive classical method, but with at least one of: no stated cost unit,
  unequal budgets, a single run without uncertainty
* 3 = competitive classical baseline **and** a stated cost unit applied to both methods **and** repeated runs
  or other uncertainty reporting

## Derived variables (computed, not coded)
* `slippage` (broad) = 1 if `comparative_language >= 1` and `comparative_evidence <= 1`.
* `slippage_explicit` (strict) = 1 if `comparative_language = 2` and `comparative_evidence <= 1`.
  Broad slippage includes papers whose only comparative wording is implied or motivational ("quantum advantage" as
  background); strict slippage counts only explicit claims. Both are always reported.
* `justified` = 1 if `comparative_language >= 1` and `comparative_evidence = 3`.

## Procedure (automated, no human raters)
This manual is the specification that `auto/coder.py` implements. The rules and lexicon (`auto/lexicon.py`, version-stamped)
were fixed before the corpus was retrieved. Papers are retrieved and screened by rule (`auto/build_corpus.py`), full
texts are extracted (`auto/fetch_fulltext.py`), every paper is coded by the same deterministic code, and each decision is
stored with the sentence that triggered it (`auto_audit_trace.jsonl`). Reliability is assessed by (a) factorial
implementation controls, (b) stability of the codes across 10 alternative specifications, and (c) a one-pattern-at-a-time
lexicon jackknife (`auto/robustness.py`). Any reader can audit a decision by applying this manual by hand to the stored
sentence. The automated coder measures the *presence of text features* named in this manual; it cannot judge whether a
cost unit was applied equally to both methods or whether budgets were equal (see the paper's Limitations).

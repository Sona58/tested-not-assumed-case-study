"""
Step 4. Reliability of the automated coder without human raters.

(a) Specification stability: the corpus is coded under 10 alternative, equally defensible specifications
    (strict/loose baselines, window sizes, language scope, negation/hedge handling, results-zone width).
    Each specification is treated as a 'rater'; Krippendorff's alpha across specifications and agreement
    with the default specification are reported.
(b) Lexicon jackknife: every single lexicon pattern is removed in turn and the corpus recoded; we report how
    many decisions change, and which papers' decisions depend on a single pattern ('fragile' papers).
"""
import copy, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from irr_analysis import boot_ci, matrix, pair_stats
from coder import Coder
from lexicon import LEXICON

CODER_CLS = Coder       # run_heldout.py sets these to CoderV12 / LEXICON_V12
LEX = LEXICON

VARIANTS = {
    "default": {},
    "baseline_strict": dict(baseline_scope="strict"),
    "window_2": dict(window=2),
    "window_5": dict(window=5),
    "language_abstract_only": dict(lang_scope="abstract"),
    "no_negation_filter": dict(negation=False),
    "no_hedge_filter": dict(hedge=False),
    "zone_narrow": dict(zone=(0.30, 0.85)),
    "zone_wide": dict(zone=(0.10, 0.95)),
    "strict_and_window_2": dict(baseline_scope="strict", window=2),
}
VARS = [("primary_category", "nominal"), ("comparative_language", "ordinal"), ("comparative_evidence", "ordinal")]


def code_all(docs, cfg=None, lex=None):
    c = CODER_CLS(lex=lex or LEX, cfg=cfg)
    return [c.code(d) for d in docs]


def wilson(k, n, z=1.96):
    if n == 0: return (np.nan, np.nan)
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def stability(docs):
    rows = []
    for name, cfg in VARIANTS.items():
        for r in code_all(docs, cfg):
            rows.append(dict(paper_id=r["paper_id"], rater=name, **{k: r[k] for k in
                        ("primary_category", "comparative_language", "comparative_evidence", "slippage", "slippage_explicit", "justified")}))
    return pd.DataFrame(rows)


def jackknife(docs):
    base = {r["paper_id"]: r for r in code_all(docs)}
    fragile, rows = {}, []
    for g, pats in LEX.items():
        for i, p in enumerate(pats):
            lex = copy.deepcopy(LEX); del lex[g][i]
            ch = dict(lang=0, ev=0, slip=0)
            for r in code_all(docs, lex=lex):
                b = base[r["paper_id"]]
                ch["lang"] += r["comparative_language"] != b["comparative_language"]
                ch["ev"] += r["comparative_evidence"] != b["comparative_evidence"]
                if r["slippage"] != b["slippage"]:
                    ch["slip"] += 1; fragile.setdefault(r["paper_id"], []).append(f"{g}: {p}")
            rows.append(dict(group=g, pattern=p, **ch))
    return pd.DataFrame(rows), fragile


def report(docs, controls_line="", recall_line=""):
    L = []; P = lambda s="": (print(s), L.append(s))
    N = len(docs)
    P(f"Automated coding report  |  papers coded: {N}  |  lexicon v{__import__('lexicon').LEX_VERSION}")
    if controls_line: P(controls_line)
    if recall_line: P(recall_line)
    base = pd.DataFrame(code_all(docs)).drop(columns="trace")
    P("\n[1] Default specification: distributions")
    for v in ("primary_category", "comparative_language", "comparative_evidence"):
        P(f"  {v:<22}" + "  ".join(f"{k}: {n}" for k, n in sorted(base[v].value_counts().items())))
    for v, lab in (("slippage", "claim slippage, broad (implied or explicit language, evidence <= 1)"),
                   ("slippage_explicit", "claim slippage, strict (explicit language, evidence <= 1)"),
                   ("justified", "justified comparative claim (language >= 1, evidence = 3)")):
        k = int(base[v].sum()); lo, hi = wilson(k, N)
        P(f"  {lab}: {k}/{N} = {100*k/N:.0f}%  (95% Wilson CI {100*lo:.0f}-{100*hi:.0f}%)")
    S = stability(docs)
    P("\n[2] Specification stability (10 specifications treated as raters)")
    P(f"  {'variable':<22}{'Krippendorff alpha [95% CI]':<30}")
    for v, metric in VARS:
        a, lo, hi = boot_ci(S, v, metric, n_boot=1000)
        P(f"  {v:<22}" + (f"{a:6.3f} [{lo:5.3f}, {hi:5.3f}]" if a == a else "  n/a (no variation)") + f"  ({metric})")
    for v in ("slippage", "slippage_explicit"):
        a, lo, hi = boot_ci(S.dropna(subset=[v]), v, "nominal", n_boot=1000)
        P(f"  {v:<22}" + (f"{a:6.3f} [{lo:5.3f}, {hi:5.3f}]" if a == a else "  n/a (no variation)") + "  (nominal)")
    P("\n  Agreement with the default specification, and slippage prevalence per specification:")
    P(f"  {'specification':<26}{'language':>9}{'evidence':>9}{'category':>9}{'slip. broad':>12}{'slip. strict':>13}")
    d0 = S[S.rater == "default"].set_index("paper_id")
    for name in VARIANTS:
        d1 = S[S.rater == name].set_index("paper_id")
        ag = lambda v: 100 * (d0[v] == d1.loc[d0.index, v]).mean()
        P(f"  {name:<26}{ag('comparative_language'):8.0f}%{ag('comparative_evidence'):8.0f}%{ag('primary_category'):8.0f}%"
          f"{100*d1['slippage'].mean():11.0f}%{100*d1['slippage_explicit'].mean():12.0f}%")
    J, fragile = jackknife(docs)
    P(f"\n[3] Lexicon jackknife ({len(J)} single-pattern removals)")
    P(f"  removals that change at least one slippage decision: {(J.slip > 0).sum()}/{len(J)}")
    P(f"  largest number of slippage decisions changed by one removal: {J.slip.max()} of {N}")
    P(f"  'fragile' papers (slippage decision depends on a single pattern): {len(fragile)}/{N}")
    for pid, why in list(fragile.items())[:10]: P(f"     {pid}: {why[0]}")
    open("auto_validation_report.txt", "w", encoding="utf8").write("\n".join(L))
    base.to_csv("auto_coding_summary.csv", index=False)
    S.to_csv("auto_specification_ratings.csv", index=False)
    J.to_csv("auto_jackknife.csv", index=False)

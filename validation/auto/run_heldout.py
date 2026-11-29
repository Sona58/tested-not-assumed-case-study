"""
Evaluate coder v1.2 on the HELD-OUT corpus, against success criteria fixed in HELDOUT_PROTOCOL.md BEFORE the run.

  python build_corpus_heldout.py --out corpus_heldout --exclude results_run1/manifest.csv
  python fetch_fulltext.py --corpus corpus_heldout
  python fetch_source.py   --corpus corpus_heldout
  python run_heldout.py    --corpus corpus_heldout --out results_heldout

Criteria (pre-specified; the script prints PASS / FAIL / NOT EVALUABLE and never changes a threshold):
  C1 verification      : v1.2 passes >= 95% of the invariance tests on held-out real sentences
  C2 convergent validity: weighted kappa >= 0.60 between text-based evidence (v1.2) and table-based structural evidence
                          (papers with LaTeX source and >= 1 table; at least 15 such papers are needed to evaluate)
  C3 stability         : Krippendorff alpha >= 0.80 across ten specifications for comparative language and evidence
  C4 topic gate        : reported only (share of papers with >= 3 creative-domain terms per 1000 words; 1 and 5 as sensitivity)
Prevalence of slippage is NOT interpreted.
"""
import argparse, csv, json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from irr_analysis import cohen_kappa, boot_ci
from coder import Coder, Doc
from coder_v12 import CoderV12
from lexicon_v12 import LEXICON_V12
from latex_source import srcdoc_from_json, structural_evidence
import robustness, metamorphic_tests

THRESH = dict(invariance=95.0, kappa=0.60, alpha=0.80, min_papers_c2=15, density=3.0)


def load_docs(corpus):
    ok = {r["id"] for r in csv.DictReader(open(f"{corpus}/fulltext_log.csv", encoding="utf8")) if r["status"] == "ok"}
    docs, meta = [], {}
    for r in csv.DictReader(open(f"{corpus}/manifest.csv", encoding="utf8")):
        if r["in_sample"] != "1" or r["screen"] != "eligible": continue
        pid = r["id"]; safe = pid.replace("/", "_"); d = None; used = None
        sp = f"{corpus}/src/{safe}.json"
        if os.path.exists(sp):
            j = json.load(open(sp, encoding="utf8"))
            if j.get("status") == "ok": d = srcdoc_from_json(pid, j); used = "latex"
        if d is None and pid in ok and os.path.exists(f"{corpus}/text/{safe}.txt"):
            d = Doc(pid, r["title"], r["abstract"], open(f"{corpus}/text/{safe}.txt", encoding="utf8").read()); used = "pdf"
        if d is not None: docs.append(d); meta[pid] = dict(title=r["title"], source=used)
    return docs, meta


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--corpus", default="corpus_heldout"); ap.add_argument("--out", default="results_heldout")
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    docs, meta = load_docs(a.corpus); out = []
    P = lambda s="": (print(s), out.append(s))
    c12, c11 = CoderV12(), Coder()
    P(f"Held-out evaluation of coder v1.2 | papers with usable text: {len(docs)} | from LaTeX source: {sum(m['source']=='latex' for m in meta.values())}")
    # ---- C4 topic gate
    dens = {d.id: c12.domain_density(d) for d in docs}
    P("\n[C4] Creative-domain density gate (terms per 1000 words)")
    for t in (1.0, THRESH["density"], 5.0):
        P(f"  threshold >= {t:g}: {sum(v >= t for v in dens.values())}/{len(docs)} papers pass" + ("   <- pre-specified" if t == THRESH["density"] else ""))
    G = [d for d in docs if dens[d.id] >= THRESH["density"]]
    P(f"  papers analysed (gated): {len(G)}")
    if len(G) < 5: P("  too few gated papers to evaluate"); open(f"{a.out}/report.txt", "w").write("\n".join(out)); return
    # ---- codes and audit trail
    res12 = [c12.code(d) for d in G]; res11 = [c11.code(d) for d in G]
    with open(f"{a.out}/audit_trace_v12.jsonl", "w", encoding="utf8") as f:
        for d, r in zip(G, res12): r = dict(r); r["title"] = meta[d.id]["title"]; r["text_source"] = meta[d.id]["source"]; f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(f"{a.out}/audit_trace_v11.jsonl", "w", encoding="utf8") as f:
        for d, r in zip(G, res11): r = dict(r); r["title"] = meta[d.id]["title"]; f.write(json.dumps(r, ensure_ascii=False) + "\n")
    df = pd.DataFrame([{k: v for k, v in r.items() if k != "trace"} for r in res12]); df.to_csv(f"{a.out}/coding_v12.csv", index=False)
    P("\n[Coder output, v1.2 (descriptive only; NOT an estimate for the literature)]")
    for v in ("comparative_language", "comparative_evidence", "primary_category"):
        P(f"  {v:<22}" + "  ".join(f"{k}: {n}" for k, n in sorted(df[v].value_counts().items())))
    P(f"  broad slippage {int(df.slippage.sum())}/{len(df)}, strict {int(df.slippage_explicit.sum())}/{len(df)}, justified {int(df.justified.sum())}/{len(df)}")
    P(f"  agreement v1.1 vs v1.2: language {100*(pd.Series([r['comparative_language'] for r in res11])==df.comparative_language).mean():.0f}%, "
      f"evidence {100*(pd.Series([r['comparative_evidence'] for r in res11])==df.comparative_evidence).mean():.0f}%")
    # ---- C2 convergent validity: text evidence vs table-based structural evidence
    P("\n[C2] Convergent validity: text-based evidence (v1.2) vs table-based structural evidence")
    pairs = [(c12.evidence(d)[0], structural_evidence(d.tables)) for d in G if hasattr(d, "tables") and d.tables]
    c2 = "NOT EVALUABLE"
    if pairs:
        t_ev, s_ev = zip(*pairs); kw = cohen_kappa(t_ev, s_ev, "linear")
        P(f"  papers with LaTeX source and >= 1 table: {len(pairs)}; exact agreement {100*np.mean(np.array(t_ev)==np.array(s_ev)):.0f}%; weighted kappa {kw:.2f}")
        P("  confusion (rows = text evidence 0-3, columns = table evidence 0-3):")
        P(pd.crosstab(pd.Series(t_ev, name="text"), pd.Series(s_ev, name="table")).to_string())
        if len(pairs) >= THRESH["min_papers_c2"]: c2 = "PASS" if kw >= THRESH["kappa"] else "FAIL"
    else: P("  no papers with parsed tables")
    # ---- C3 stability
    robustness.CODER_CLS, robustness.LEX = CoderV12, LEXICON_V12
    S = robustness.stability(G)
    P("\n[C3] Stability across ten specifications (v1.2)")
    c3_vals = []
    for v, metric in robustness.VARS:
        al, lo, hi = boot_ci(S, v, metric, n_boot=1000)
        P(f"  {v:<22}" + (f"alpha {al:.3f} [{lo:.3f}, {hi:.3f}]" if al == al else "alpha n/a (no variation)"))
        if v in ("comparative_language", "comparative_evidence") and al == al: c3_vals.append(al)
    c3 = "NOT EVALUABLE" if not c3_vals else ("PASS" if min(c3_vals) >= THRESH["alpha"] and len(c3_vals) == 2 else
                                              "FAIL" if min(c3_vals) < THRESH["alpha"] else "PARTLY EVALUABLE (one variable had no variation)")
    S.to_csv(f"{a.out}/specification_ratings_v12.csv", index=False)
    # ---- C1 verification on held-out real sentences
    mdf, nl, ne = metamorphic_tests.run(f"{a.out}/audit_trace_v11.jsonl")
    mdf.to_csv(f"{a.out}/metamorphic_results.csv", index=False)
    inv = mdf[(mdf.version == "v1.2") & mdf.test.str.contains("invariance")]
    rate = 100 * inv.passed.sum() / max(1, inv.n.sum())
    P(f"\n[C1] Metamorphic verification on {nl} held-out language and {ne} evidence sentences")
    for t, g in mdf.groupby("test"):
        r = {v: f"{int(x.passed.sum())}/{int(x.n.sum())}" for v, x in g.groupby("version")}
        P(f"  {t:<46} v1.1 {r.get('v1.1','-'):>7}   v1.2 {r.get('v1.2','-'):>7}")
    P(f"  v1.2 invariance tests overall: {rate:.1f}%")
    P("\n=== Pre-specified criteria ===")
    P(f"  C1 verification (invariance >= {THRESH['invariance']:.0f}%): {'PASS' if rate >= THRESH['invariance'] else 'FAIL'}")
    P(f"  C2 convergent validity (weighted kappa >= {THRESH['kappa']}, n >= {THRESH['min_papers_c2']}): {c2}")
    P(f"  C3 stability (alpha >= {THRESH['alpha']} for language and evidence): {c3}")
    open(f"{a.out}/report.txt", "w", encoding="utf8").write("\n".join(out))


if __name__ == "__main__":
    main()

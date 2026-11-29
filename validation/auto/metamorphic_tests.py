"""
Metamorphic verification of the coder on REAL sentences (taken from the audit trail of a corpus run).

A metamorphic test applies a known transformation to a real sentence and checks that the code changes in the
direction the codebook requires (or does not change at all, for invariance tests). Expected outcomes are fixed by
construction, so no labelling is needed. This is VERIFICATION (does the implementation behave as specified?),
not validation (are the specified rules right?): tests such as negation, citation and disclaimer insertion were
written from the codebook but, like v1.2, are motivated by the errors found in the audit, so they are not independent
of v1.2's design. The invariance tests are the independent part.

  python metamorphic_tests.py results_run1/auto_audit_trace.jsonl
"""
import json, random, sys
import pandas as pd
from coder import Coder, Doc
from coder_v12 import CoderV12
from synthetic_controls import FILL

lower1 = lambda s: s[:1].lower() + s[1:]
end = lambda s: s if s.rstrip()[-1:] in ".!?" else s.rstrip() + "."
COST, REP = "The comparison counts the number of oracle calls for both methods.", "All values are averaged over 20 runs with different seeds."


def lang_doc(sent, pos=5, raw=None):
    body = list(FILL); body[pos] = raw if raw is not None else end(sent)
    return Doc("m", "A study", "A neutral abstract about a quantum system.", " ".join(body))


def ev_doc(sent, pos=60, extra=None, raw=None):
    body = list(FILL); body[pos] = raw if raw is not None else end(sent)
    for off, t in (extra or []): body[pos + off] = t
    return Doc("m", "A study", "A neutral abstract about a quantum system.", " ".join(body))


def code(coder, d):
    r = coder.code(d); return r["comparative_language"], r["comparative_evidence"]


def run(trace_path):
    tr = [json.loads(l) for l in open(trace_path, encoding="utf8")]
    lang_s = sorted({t["sentence"] for r in tr for t in r["trace"]["language"]})
    ev_s = sorted({t["sentence"] for r in tr for t in r["trace"]["evidence"]})
    own = lambda s: "In this work, we show that " + lower1(end(s))
    rows = []
    for name, coder in (("v1.1", Coder()), ("v1.2", CoderV12())):
        rng = random.Random(7)
        # --- language: base = real sentences rewritten as own-work claims, kept if the coder codes them >= 1
        base = [(s, own(s)) for s in lang_s]
        base = [(s, o) for s, o in base if code(coder, lang_doc(None, raw=o))[0] >= 1]
        def L(test, expect, make):
            ok = n = 0
            for s, o in base:
                t = make(s, o)
                if t is None or t[0] is None: continue
                n += 1; ok += expect(code(coder, lang_doc(None, raw=t[0], pos=t[1] if len(t) > 1 else 5))[0], code(coder, lang_doc(None, raw=o))[0])
            rows.append((name, "language", test, n, ok))
        L("negation inserted -> 0", lambda c, c0: c == 0, lambda s, o: ("We do not claim that " + lower1(end(s)),))
        L("citation marker added -> 0", lambda c, c0: c == 0, lambda s, o: (o[:-1] + " [12].",))
        L("framed as others' claim -> 0", lambda c, c0: c == 0, lambda s, o: ("It has been argued that " + lower1(end(s)),))
        L("disclaimer added -> 0", lambda c, c0: c == 0, lambda s, o: (o[:-1] + ", although this remains unclear.",))
        L("hedge added -> not higher, <= 1", lambda c, c0: c <= min(c0, 1), lambda s, o: ("In this work we hope that " + lower1(end(s)),))
        L("whitespace noise (invariance)", lambda c, c0: c == c0, lambda s, o: (o.replace(" ", "  ", 3),))
        L("upper case (invariance)", lambda c, c0: c == c0, lambda s, o: (o.upper(),))
        L("moved within intro (invariance)", lambda c, c0: c == c0, lambda s, o: (o, 20))
        L("line-break hyphenation (invariance)", lambda c, c0: c == c0,
          lambda s, o: (o.replace("algorithm", "algo-\nrithm", 1) if "algorithm" in o else None,))
        L("classical -> conventional (invariance)", lambda c, c0: c == c0,
          lambda s, o: (o.replace("classical", "conventional") if "classical" in o else None,))
        # --- evidence: base = real comparison sentences coded 2 in place
        evb = [s for s in ev_s if code(coder, ev_doc(s))[1] == 2]
        def E(test, expect, make):
            ok = n = 0
            for s in evb:
                kw = make(s)
                if kw is None: continue
                n += 1; ok += expect(code(coder, ev_doc(s, **kw))[1])
            rows.append((name, "evidence", test, n, ok))
        E("negation inserted -> <= 1", lambda c: c <= 1, lambda s: dict(raw="We do not report that " + lower1(end(s))))
        E("citation marker added -> <= 1", lambda c: c <= 1, lambda s: dict(raw=end(s)[:-1] + " [7]."))
        E("cost unit + repeats adjacent -> 3", lambda c: c == 3, lambda s: dict(extra=[(1, COST), (2, REP)]))
        E("cost unit + repeats far away -> stays 2", lambda c: c == 2, lambda s: dict(extra=[(40, COST), (41, REP)]))
        E("whitespace noise (invariance)", lambda c: c == 2, lambda s: dict(raw=end(s).replace(" ", "  ", 3)))
        E("upper case (invariance)", lambda c: c == 2, lambda s: dict(raw=end(s).upper()))
        E("moved within zone (invariance)", lambda c: c == 2, lambda s: dict(pos=45))
    df = pd.DataFrame(rows, columns=["version", "variable", "test", "n", "passed"])
    df["pass_rate"] = (100 * df.passed / df.n.clip(lower=1)).round(0)
    return df, len(lang_s), len(ev_s)


if __name__ == "__main__":
    df, nl, ne = run(sys.argv[1] if len(sys.argv) > 1 else "results_run1/auto_audit_trace.jsonl")
    print(f"real sentences available: {nl} language, {ne} evidence\n")
    w = df.pivot_table(index=["variable", "test"], columns="version", values=["passed", "n"], aggfunc="first")
    out = []
    for (var, test), r in w.iterrows():
        out.append(f"{var:<9}{test:<42} v1.1: {int(r[('passed','v1.1')])}/{int(r[('n','v1.1')])}   v1.2: {int(r[('passed','v1.2')])}/{int(r[('n','v1.2')])}")
    print("\n".join(out)); df.to_csv("metamorphic_results.csv", index=False)
    inv = df[df.test.str.contains("invariance")]
    for v in ("v1.1", "v1.2"):
        d = inv[inv.version == v]; print(f"\n{v} invariance tests overall: {int(d.passed.sum())}/{int(d.n.sum())} = {100*d.passed.sum()/d.n.sum():.1f}%")

"""
One-command pipeline.   python run_all.py            (full run: needs internet)
                        python run_all.py --demo     (offline smoke test on synthetic documents; NOT results)
"""
import argparse, csv, json, os, subprocess, sys
import synthetic_controls
from coder import Coder, Doc
import robustness


def load_corpus(corpus):
    docs = []
    ok = {r["id"] for r in csv.DictReader(open(f"{corpus}/fulltext_log.csv", encoding="utf8")) if r["status"] == "ok"}
    for r in csv.DictReader(open(f"{corpus}/manifest.csv", encoding="utf8")):
        if r["in_sample"] != "1" or r["screen"] != "eligible" or r["id"] not in ok: continue
        p = f"{corpus}/text/{r['id'].replace('/', '_')}.txt"
        if os.path.exists(p):
            docs.append(Doc(r["id"], r["title"], r["abstract"], open(p, encoding="utf8").read()))
    return docs


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--corpus", default="corpus"); ap.add_argument("--demo", action="store_true")
    ap.add_argument("--skip-build", action="store_true", help="reuse corpus/manifest.csv (skip the arXiv query)")
    ap.add_argument("--skip-fetch", action="store_true", help="reuse downloaded PDFs/texts"); a = ap.parse_args()
    ok, n = synthetic_controls.run()
    ctrl = f"Implementation controls: {ok}/{n} synthetic documents coded exactly as specified."
    if a.demo:
        import random
        random.seed(1)
        docs = [synthetic_controls.build(random.choice(list(synthetic_controls.LANG)), "competitive", random.randint(0, 1),
                                        random.randint(0, 1), random.randint(0, 1)) for _ in range(30)]
        for i, d in enumerate(docs): d.id = f"demo{i:02d}"
        robustness.report(docs, "*** DEMO on synthetic documents: NOT results ***\n" + ctrl); return
    if not a.skip_build:
        subprocess.check_call([sys.executable, "build_corpus.py", "--out", a.corpus])
    if not a.skip_fetch:
        subprocess.check_call([sys.executable, "fetch_fulltext.py", "--corpus", a.corpus])  # resumable
    docs = load_corpus(a.corpus)
    rc = list(csv.DictReader(open(f"{a.corpus}/recall_check.csv", encoding="utf8")))
    recall = (f"Corpus recall check against the independent seed list: retrieved {sum(int(r['retrieved']) for r in rc)}/{len(rc)}, "
              f"passed screening {sum(int(r['eligible']) for r in rc)}/{len(rc)}.")
    coder = Coder()
    with open("auto_audit_trace.jsonl", "w", encoding="utf8") as f:
        for d in docs:
            res = coder.code(d); res["title"] = d.title; f.write(json.dumps(res, ensure_ascii=False) + "\n")
    robustness.report(docs, ctrl, recall)


if __name__ == "__main__":
    main()

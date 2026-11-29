"""
HELD-OUT corpus for testing coder v1.2 (v1.2 was derived from the audit of corpus run 1, so it must be tested on
papers that were NOT in run 1). Differences from build_corpus.py (left untouched, as used in run 1):
  * a wider query (more creative-domain terms), so the held-out set is not simply the leftover of run 1
  * every record retrieved in run 1 is excluded (rule E4), not only the sampled ones
  * screening is by title/abstract as before; the on-topic decision is made later by a full-text density gate (run_heldout.py)
  python build_corpus_heldout.py --out corpus_heldout --exclude results_run1/manifest.csv --seed 2027 --max-sample 60
"""
import argparse, csv, datetime, os, random, re, time, urllib.parse, urllib.request
from build_corpus import parse, S1_QUANTUM, E1_INSPIRED, E2_NONPRIMARY, E3_COGNITION

HELDOUT_QUERY = ('abs:quantum AND (abs:music OR abs:musical OR abs:melody OR abs:audio OR abs:sound OR abs:sonification '
                 'OR abs:creative OR abs:creativity OR abs:artistic OR abs:"quantum art" OR abs:"generative art" OR abs:painting '
                 'OR abs:poetry OR abs:poem OR abs:"style transfer" OR abs:"procedural content" OR abs:"level generation" OR abs:game)')
S2_WIDE = re.compile(r"\b(music\w*|melod\w+|audio|sound\w*|sonif\w+|creativ\w+|artistic|quantum art|generative art|painting|poem|poetry|"
                     r"style transfer|procedural content|level generation|games?)\b", re.I)


def fetch_page(start, n=200, retries=3):
    q = urllib.parse.quote(f"({HELDOUT_QUERY}) AND submittedDate:[201401010000 TO {datetime.date.today():%Y%m%d}2359]")
    url = f"http://export.arxiv.org/api/query?search_query={q}&start={start}&max_results={n}&sortBy=submittedDate&sortOrder=ascending"
    for k in range(retries):
        try:
            with urllib.request.urlopen(url, timeout=60) as r: return r.read()
        except Exception as e:
            print("  retry", k + 1, e); time.sleep(5)
    raise SystemExit("arXiv API unreachable")


def screen(rec, seen):
    ta = rec["title"] + " " + rec["abstract"]
    if rec["id"] in seen: return "excluded", "E4: retrieved in development corpus (run 1)"
    if not S1_QUANTUM.search(ta): return "excluded", "S1: no quantum-computing term"
    if not S2_WIDE.search(ta): return "excluded", "S2: no creative-domain term"
    if E1_INSPIRED.search(ta) and len(S1_QUANTUM.findall(ta)) < 2: return "excluded", "E1: quantum-inspired without quantum computation"
    if E3_COGNITION.search(ta) and len(S1_QUANTUM.findall(ta)) < 2: return "excluded", "E3: quantum cognition / quantum-like model"
    if E2_NONPRIMARY.search(rec["title"]): return "excluded", "E2: survey/review/perspective (title)"
    return "eligible", ""


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="corpus_heldout"); ap.add_argument("--exclude", nargs="*", default=[])
    ap.add_argument("--seed", type=int, default=2027); ap.add_argument("--max-sample", type=int, default=60); a = ap.parse_args()
    seen = {r["id"] for p in a.exclude for r in csv.DictReader(open(p, encoding="utf8")) if r["source"] == "arxiv"}
    os.makedirs(f"{a.out}/raw", exist_ok=True)
    recs, start = [], 0
    while len(recs) < 3000:
        xml = fetch_page(start); open(f"{a.out}/raw/page_{start:05d}.xml", "wb").write(xml)
        page = parse(xml); recs += page; print(f"retrieved {len(recs)} records")
        if len(page) < 200: break
        start += 200; time.sleep(3)
    for r in recs: r["screen"], r["reason"] = screen(r, seen)
    elig = sorted(r["id"] for r in recs if r["screen"] == "eligible")
    chosen = set(random.Random(a.seed).sample(elig, a.max_sample)) if len(elig) > a.max_sample else set(elig)
    for r in recs: r["in_sample"] = int(r["id"] in chosen); r["pdf_url"] = ""
    cols = ["id", "version", "source", "title", "published", "screen", "reason", "in_sample", "pdf_url", "abstract"]
    with open(f"{a.out}/manifest.csv", "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore"); w.writeheader(); w.writerows(recs)
    from collections import Counter
    print(f"\nretrieved {len(recs)} | eligible after title/abstract screening {len(elig)} | sampled {len(chosen)} (seed {a.seed})")
    print("exclusion reasons:", dict(Counter(r["reason"][:3] for r in recs if r["screen"] == "excluded")))


if __name__ == "__main__":
    main()

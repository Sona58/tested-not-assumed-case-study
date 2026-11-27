"""
Step 1. Build the corpus from the arXiv API with a fixed query, automatic (rule-based) screening,
a seeded random sample, and a recall check against seed_papers.csv.  No human screening.

  python build_corpus.py --out corpus --seed 2026 --max-sample 60
"""
import argparse, csv, datetime, os, random, re, sys, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

QUERY = ('abs:quantum AND (abs:music OR abs:musical OR abs:melody OR abs:melodic OR abs:"algorithmic composition" '
         'OR abs:"music composition" OR abs:creative OR abs:creativity OR abs:artistic OR abs:"quantum art" '
         'OR abs:"generative art" OR abs:poetry OR abs:"sound synthesis" OR abs:sonification)')
NS = {"a": "http://www.w3.org/2005/Atom"}

S1_QUANTUM = re.compile(r"\b(qubits?|quantum circuits?|quantum comput\w+|quantum anneal\w+|quantum algorithms?|QAOA|Grover\w*|variational quantum|"
                        r"quantum machine learning|quantum neural|Qiskit|IBM Q\w*|quantum hardware|quantum walks?|quantum processor|D-?Wave)\b", re.I)
S2_CREATIVE = re.compile(r"\b(music\w*|melod\w+|algorithmic composition|compos(e|er|ing) music|creativ\w+|artistic|quantum art|generative art|"
                         r"poem|poetry|sound synthesis|sonification|painting|visual art)\b", re.I)
E1_INSPIRED = re.compile(r"quantum[- ]inspired", re.I)
E2_NONPRIMARY = re.compile(r"\b(survey|review|perspective|overview|roadmap|manifesto|position paper|tutorial)\b", re.I)
E3_COGNITION = re.compile(r"\b(quantum cognition|quantum[- ]like|quantum probability model)\b", re.I)


def fetch_page(start, n=200, retries=3):
    q = urllib.parse.quote(f"({QUERY}) AND submittedDate:[201401010000 TO {datetime.date.today():%Y%m%d}2359]")
    url = f"http://export.arxiv.org/api/query?search_query={q}&start={start}&max_results={n}&sortBy=submittedDate&sortOrder=ascending"
    for k in range(retries):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except Exception as e:
            print("  retry", k + 1, e); time.sleep(5)
    raise SystemExit("arXiv API unreachable")


def parse(xml_bytes):
    out = []
    for e in ET.fromstring(xml_bytes).findall("a:entry", NS):
        full = e.find("a:id", NS).text
        m = re.search(r"abs/(.+?)(v\d+)?$", full)
        out.append(dict(id=m.group(1), version=(m.group(2) or "v1"), source="arxiv",
                        title=" ".join(e.find("a:title", NS).text.split()),
                        abstract=" ".join(e.find("a:summary", NS).text.split()),
                        published=e.find("a:published", NS).text[:10]))
    return out


def screen(rec):
    ta = rec["title"] + " " + rec["abstract"]
    if not S1_QUANTUM.search(ta): return "excluded", "S1: no quantum-computing term"
    if not S2_CREATIVE.search(ta): return "excluded", "S2: no creative-domain term"
    if E1_INSPIRED.search(ta) and len(S1_QUANTUM.findall(ta)) < 2: return "excluded", "E1: quantum-inspired without quantum computation"
    if E3_COGNITION.search(ta) and len(S1_QUANTUM.findall(ta)) < 2: return "excluded", "E3: quantum cognition / quantum-like model"
    if E2_NONPRIMARY.search(rec["title"]): return "excluded", "E2: survey/review/perspective (title)"
    return "eligible", ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="corpus"); ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--max-sample", type=int, default=60)
    a = ap.parse_args()
    os.makedirs(f"{a.out}/raw", exist_ok=True)
    recs, start = [], 0
    while True:
        xml = fetch_page(start)
        open(f"{a.out}/raw/page_{start:05d}.xml", "wb").write(xml)
        page = parse(xml); recs += page
        print(f"retrieved {len(recs)} records"); 
        if len(page) < 200: break
        start += 200; time.sleep(3)
    for r in recs:
        r["screen"], r["reason"] = screen(r)
    elig = sorted(r["id"] for r in recs if r["screen"] == "eligible")
    rng = random.Random(a.seed)
    chosen = set(rng.sample(elig, a.max_sample)) if len(elig) > a.max_sample else set(elig)
    for r in recs:
        r["in_sample"] = int(r["id"] in chosen)
    # supplementary open-access sources outside arXiv (screened after text extraction)
    for row in csv.DictReader(open("extra_sources.csv", encoding="utf8")):
        recs.append(dict(id=row["id"], version="", source="extra", title=row["title"], abstract="", published=row["year"],
                         screen="pending", reason="screened after text extraction", in_sample=1, pdf_url=row["pdf_url"]))
    cols = ["id", "version", "source", "title", "published", "screen", "reason", "in_sample", "pdf_url", "abstract"]
    with open(f"{a.out}/manifest.csv", "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore"); w.writeheader(); w.writerows(recs)
    # recall check against the independently compiled seed list
    ids = {r["id"]: r for r in recs}
    rows = []
    for s in csv.DictReader(open("seed_papers.csv", encoding="utf8")):
        r = ids.get(s["arxiv_id"])
        rows.append(dict(arxiv_id=s["arxiv_id"], short_title=s["short_title"], retrieved=int(r is not None),
                         eligible=int(bool(r) and r["screen"] == "eligible"), in_sample=int(bool(r) and r["in_sample"] == 1),
                         reason="" if r is None else r["reason"]))
    with open(f"{a.out}/recall_check.csv", "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    n = len(rows)
    print(f"\nrecords retrieved: {sum(r['source']=='arxiv' for r in recs)} | eligible: {len(elig)} | sampled: {len(chosen)} (seed {a.seed})")
    print(f"recall against seed list: retrieved {sum(r['retrieved'] for r in rows)}/{n}, eligible {sum(r['eligible'] for r in rows)}/{n}")
    for r in rows:
        if not r["eligible"]: print("   not eligible:", r["arxiv_id"], r["short_title"][:60], "|", r["reason"] or "not retrieved by query")


if __name__ == "__main__":
    main()

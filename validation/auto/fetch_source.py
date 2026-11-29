"""
Download the arXiv LaTeX source (e-print) of every sampled paper and parse it (latex_source.py).
Writes corpus/src/<id>.json ({"status": ...} if no source or parse failure; the PDF text is then used).
  python fetch_source.py --corpus corpus_heldout
"""
import argparse, csv, json, os, time, urllib.request
from latex_source import parse_source


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--corpus", default="corpus_heldout"); a = ap.parse_args()
    os.makedirs(f"{a.corpus}/src", exist_ok=True); log = []
    for r in csv.DictReader(open(f"{a.corpus}/manifest.csv", encoding="utf8")):
        if r["in_sample"] != "1": continue
        pid = r["id"].replace("/", "_"); dest = f"{a.corpus}/src/{pid}.json"
        if os.path.exists(dest): continue
        try:
            req = urllib.request.Request(f"https://arxiv.org/e-print/{r['id']}", headers={"User-Agent": "tested-not-assumed-reproducibility/1.0"})
            blob = urllib.request.urlopen(req, timeout=90).read()
            d = parse_source(r["id"], blob)
            out = dict(status="ok" if d.parse_ok else "parse_incomplete", title=d.title, abstract=d.abstract, sections=d.sections,
                       tables=d.tables, n_cites=d.n_cites)
        except Exception as e:
            out = dict(status=f"failed: {type(e).__name__}: {str(e)[:80]}")
        with open(dest, "w", encoding="utf8") as f: json.dump(out, f, ensure_ascii=False)
        log.append((r["id"], out["status"])); print(f"{r['id']:>16} {out['status']}"); time.sleep(3)
    with open(f"{a.corpus}/source_log.csv", "w", newline="", encoding="utf8") as f:
        w = csv.writer(f); w.writerow(["id", "status"]); w.writerows(log)


if __name__ == "__main__":
    main()

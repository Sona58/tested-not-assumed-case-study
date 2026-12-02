"""
Step 2. Download open full texts of the sampled papers and extract plain text (pypdf).
Records SHA-256 of each PDF. Papers whose text cannot be extracted are excluded with a logged reason.
  python fetch_fulltext.py --corpus corpus
"""
import argparse, csv, hashlib, os, re, time, urllib.request
from pypdf import PdfReader


def download(url, dest):
    req = urllib.request.Request(url, headers={"User-Agent": "tested-not-assumed-reproducibility/1.0"})
    with urllib.request.urlopen(req, timeout=90) as r:
        data = r.read()
    open(dest, "wb").write(data)
    return hashlib.sha256(data).hexdigest()


def extract(path):
    r = PdfReader(path)
    txt = "\n".join((p.extract_text() or "") for p in r.pages)
    txt = txt.encode("utf-8", "replace").decode("utf-8")      # lone surrogate characters made some PDFs unwritable (UnicodeEncodeError)
    return txt, len(r.pages)


def abstract_from_text(txt):
    m = re.search(r"abstract[\s.:\u2014-]*", txt, re.I)
    seg = txt[m.end(): m.end() + 2200] if m else txt[:2200]
    cut = re.search(r"\b(keywords?|index terms|1\.?\s+introduction|introduction)\b", seg, re.I)
    return " ".join((seg[:cut.start()] if cut and cut.start() > 300 else seg).split())


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--corpus", default="corpus"); a = ap.parse_args()
    os.makedirs(f"{a.corpus}/pdf", exist_ok=True); os.makedirs(f"{a.corpus}/text", exist_ok=True)
    rows = list(csv.DictReader(open(f"{a.corpus}/manifest.csv", encoding="utf8")))
    log = []
    for r in rows:
        if r["in_sample"] != "1": continue
        pid = r["id"].replace("/", "_")
        url = r.get("pdf_url") or f"https://arxiv.org/pdf/{r['id']}{r['version']}"
        dest = f"{a.corpus}/pdf/{pid}.pdf"
        try:
            sha = download(url, dest) if not os.path.exists(dest) else hashlib.sha256(open(dest, "rb").read()).hexdigest()
            txt, pages = extract(dest)
            status = "ok" if len(txt) > 3000 else "excluded: text extraction failed or too short"
            open(f"{a.corpus}/text/{pid}.txt", "w", encoding="utf8").write(txt)
            if r["source"] == "extra" and not r["abstract"]:
                r["abstract"] = abstract_from_text(txt)
        except Exception as e:
            sha, pages, status = "", 0, f"excluded: download failed ({type(e).__name__})"
        log.append(dict(id=r["id"], url=url, sha256=sha, pages=pages, status=status))
        print(f"{r['id']:>18}  {status}"); time.sleep(3)
    with open(f"{a.corpus}/fulltext_log.csv", "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=["id", "url", "sha256", "pages", "status"]); w.writeheader(); w.writerows(log)
    # persist abstracts extracted for supplementary sources; apply the same screening rules to them
    from build_corpus import screen
    for r in rows:
        if r["source"] == "extra" and r["abstract"]:
            r["screen"], r["reason"] = screen(r)
    with open(f"{a.corpus}/manifest.csv", "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


if __name__ == "__main__":
    main()

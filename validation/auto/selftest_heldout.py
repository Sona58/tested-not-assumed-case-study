"""Plumbing test of the held-out pipeline on a synthetic corpus (NOT results). python selftest_heldout.py
All files are opened with `with`, so nothing stays open and the temporary folder can be deleted on Windows too."""
import csv, json, os, random, shutil, subprocess, sys, tempfile
import synthetic_controls as sc

DOM = "The melody and the music were composed with sound and rhythm in a creative game. "


def write_synthetic_corpus(tmp):
    random.seed(3); c = os.path.join(tmp, "corpus"); os.makedirs(os.path.join(c, "text")); os.makedirs(os.path.join(c, "src"))
    man, log = [], []
    for i in range(24):
        d = sc.build(random.choice(list(sc.LANG)), "competitive", random.randint(0, 1), random.randint(0, 1), random.randint(0, 1))
        pid = f"selftest.{i:03d}"; txt = (DOM * 40) + " ".join(d.body)
        with open(os.path.join(c, "text", f"{pid}.txt"), "w", encoding="utf8") as f: f.write(txt)
        tab = [["Method", "Runtime (s)"], ["QAOA", "12.1 ± 0.4"], ["Simulated annealing", "3.2 ± 0.1"]] if i % 2 else [["Method", "Quality"], ["QAOA", "0.8"]]
        secs = [["Introduction", DOM * 10], ["Method", " ".join(d.body[:40])], ["Results", " ".join(d.body[40:])], ["Conclusion", DOM * 5]]
        with open(os.path.join(c, "src", f"{pid}.json"), "w", encoding="utf8") as f:
            json.dump(dict(status="ok", title="A musical generation system", abstract=sc.LANG["explicit"][0], sections=secs,
                           tables=[dict(caption="Results of the comparison.", rows=tab)], n_cites=3), f, ensure_ascii=False)
        man.append(dict(id=pid, version="v1", source="arxiv", title="A musical generation system", published="2025", screen="eligible",
                        reason="", in_sample="1", pdf_url="", abstract=sc.LANG["explicit"][0]))
        log.append(dict(id=pid, url="", sha256="", pages=1, status="ok"))
    for name, rows in (("manifest", man), ("fulltext_log", log)):
        with open(os.path.join(c, f"{name}.csv"), "w", newline="", encoding="utf8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    return c


def main():
    tmp = tempfile.mkdtemp()
    try:
        c = write_synthetic_corpus(tmp)
        r = subprocess.run([sys.executable, "run_heldout.py", "--corpus", c, "--out", os.path.join(tmp, "out")],
                           capture_output=True, text=True, encoding="utf-8")
        print(r.stdout if r.returncode == 0 else r.stderr[-1800:])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)       # never let cleanup hide the result


if __name__ == "__main__":
    main()

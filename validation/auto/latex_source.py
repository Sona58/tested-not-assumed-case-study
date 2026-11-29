"""
Parse an arXiv LaTeX source (e-print) into a structured document.

  * sections -> zones: introduction/background, method, results/experiments, conclusion
  * \\cite{..} -> [CITE]  (so cited statements can be excluded), math -> MATH, tables parsed into rows
  * structural_evidence(): comparison evidence read from TABLES (rows labelled with quantum and classical methods,
    cost-unit columns, +/- cells). This is an independent feature source for convergent validity with the text coder.

If anything fails, the caller falls back to PDF text. All failures are logged, never hidden.
"""
import gzip, io, re, tarfile
from coder import split_sentences
from lexicon import LEXICON

ZONES = [("conclusion", r"conclu|summary|outlook|future work|closing"),
         ("intro", r"introduc|background|related work|motivation|preliminar|overview|literature"),
         ("results", r"result|experiment|evaluat|benchmark|comparison|discussion|analysis|performance|simulation|case stud"),
         ("method", r"method|approach|algorithm|implement|model|design|setup|framework|architecture|formulat|system")]


def load_tex_files(blob):
    """arXiv e-print: gzip'd tar of files, or a gzip'd single .tex file."""
    files = {}
    try:
        with tarfile.open(fileobj=io.BytesIO(blob), mode="r:*") as t:
            for m in t.getmembers():
                if m.isfile() and m.name.lower().endswith(".tex"):
                    files[m.name] = t.extractfile(m).read().decode("utf-8", "ignore")
    except tarfile.TarError:
        try:
            files["main.tex"] = gzip.decompress(blob).decode("utf-8", "ignore")
        except Exception:
            files["main.tex"] = blob.decode("utf-8", "ignore")
    return files


def inline_inputs(files, depth=0):
    mains = [n for n, t in files.items() if "\\begin{document}" in t]
    if not mains:
        raise ValueError("no main .tex file")
    main = max(mains, key=lambda n: len(files[n]))
    byname = {n.rsplit("/", 1)[-1].rsplit(".", 1)[0]: t for n, t in files.items()}

    def expand(t, d):
        if d > 5: return t
        def sub(m):
            key = m.group(2).strip().rsplit("/", 1)[-1].rsplit(".", 1)[0]
            return expand(byname.get(key, ""), d + 1)
        return re.sub(r"\\(input|include)\{([^}]*)\}", sub, t)
    return expand(files[main], 0)


def strip_comments(t):
    return re.sub(r"(?<!\\)%.*", "", t)


def brace_arg(t, start):
    """text inside the balanced {...} that opens at t[start]"""
    depth = 0
    for i in range(start, len(t)):
        if t[i] == "{": depth += 1
        elif t[i] == "}":
            depth -= 1
            if depth == 0: return t[start + 1:i], i + 1
    return t[start + 1:], len(t)


def clean_inline(t):
    # keep +/- signs (and the numbers around them) that sit inside inline math, e.g. $12.1 \\pm 0.4$
    t = re.sub(r"\$([^$]*\\pm[^$]*)\$", lambda m: " " + m.group(1).replace("\\pm", "±") + " ", t)
    t = t.replace("\\pm", "±")
    t = re.sub(r"\\cite[a-zA-Z]*\*?(\[[^\]]*\])*\{[^}]*\}", " [CITE] ", t)
    t = re.sub(r"\\(eqref|ref|autoref|cref|Cref)\{[^}]*\}", " REF ", t)
    t = re.sub(r"\$\$.*?\$\$|\\\[.*?\\\]", " MATH ", t, flags=re.S)
    t = re.sub(r"\$[^$]*\$", " MATH ", t)
    t = t.replace("\\pm", "±").replace("\\%", "%").replace("\\&", "&")
    t = re.sub(r"\\(begin|end)\{[^}]*\}", " ", t)
    t = re.sub(r"\\item\b", " . ", t)
    for _ in range(4):
        t2 = re.sub(r"\\(textbf|textit|emph|texttt|textsc|text|mathrm|mathbf|underline|footnote)\{([^{}]*)\}", r"\2", t)
        if t2 == t: break
        t = t2
    t = re.sub(r"\\label\{[^}]*\}", " ", t)
    t = re.sub(r"\\[a-zA-Z@]+\*?", " ", t)
    t = re.sub(r"[{}~]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def parse_tables(t):
    tables = []
    for m in re.finditer(r"\\begin\{table\*?\}(.*?)\\end\{table\*?\}", t, flags=re.S):
        blk = m.group(1)
        cap = ""
        cm = re.search(r"\\caption(\[[^\]]*\])?\{", blk)
        if cm: cap, _ = brace_arg(blk, cm.end() - 1)
        tab = re.search(r"\\begin\{tabular\*?\}(\{[^}]*\})?(.*?)\\end\{tabular\*?\}", blk, flags=re.S)
        rows = []
        if tab:
            body = re.sub(r"\\(hline|toprule|midrule|bottomrule|cline\{[^}]*\})", "", tab.group(2))
            for r in body.split("\\\\"):
                cells = [clean_inline(c) for c in r.split("&")]
                if any(cells): rows.append(cells)
        tables.append(dict(caption=clean_inline(cap), rows=rows))
    return tables


class SrcDoc:
    def __init__(self, paper_id, title, abstract, sections, tables, n_cites):
        self.id, self.title, self.abstract, self.tables, self.n_cites = paper_id, title, abstract, tables, n_cites
        self.ta_sents = split_sentences(title + ". " + abstract)
        self.sections = sections
        self.body = [s for _, txt in sections for s in split_sentences(txt)]
        self.n = len(self.body)
        z = {"intro": [], "method": [], "results": [], "conclusion": [], "other": []}
        for name, txt in sections:
            key = "other"
            for zn, rx in ZONES:
                if re.search(rx, name, re.I): key = zn; break
            z[key] += split_sentences(txt)
        self.zones = z
        lang = z["intro"] + z["conclusion"]; ev = z["method"] + z["results"]
        self.lang_scope_sents = lang if lang else None
        self.evidence_sents = ev if ev else None
        # captions of tables are comparison evidence too
        if self.evidence_sents is not None:
            self.evidence_sents = self.evidence_sents + [t["caption"] for t in tables if len(t["caption"]) > 20]


def parse_source(paper_id, blob):
    t = strip_comments(inline_inputs(load_tex_files(blob)))
    title = ""
    m = re.search(r"\\title(\[[^\]]*\])?\{", t)
    if m: title = clean_inline(brace_arg(t, m.end() - 1)[0])
    am = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", t, flags=re.S)
    abstract = clean_inline(am.group(1)) if am else ""
    body = t.split("\\begin{document}", 1)[-1]
    body = re.split(r"\\begin\{thebibliography\}|\\bibliography\{|\\end\{document\}", body)[0]
    tables = parse_tables(body)
    body = re.sub(r"\\begin\{table\*?\}.*?\\end\{table\*?\}", " ", body, flags=re.S)
    body = re.sub(r"\\begin\{(equation|align|eqnarray|gather|multline)\*?\}.*?\\end\{\1\*?\}", " MATH ", body, flags=re.S)
    body = re.sub(r"\\begin\{(figure|tikzpicture)\*?\}.*?\\end\{\1\*?\}", lambda m: _caption_only(m.group(0)), body, flags=re.S)
    parts = re.split(r"\\(?:sub)*section\*?\{", body)
    sections = []
    heads = re.findall(r"\\((?:sub)*section)\*?\{", body)
    if len(parts) > 1:
        sections.append(("preamble", clean_inline(parts[0])))
        for part in parts[1:]:
            name, end = brace_arg("{" + part, 0)
            sections.append((clean_inline(name), clean_inline(part[end - 1:])))
    else:
        sections.append(("all", clean_inline(body)))
    n_cites = len(re.findall(r"\\cite", body))
    d = SrcDoc(paper_id, title, abstract, sections, tables, n_cites)
    d.parse_ok = bool(abstract) and len(sections) >= 3 and d.n > 40
    return d


def _caption_only(block):
    cm = re.search(r"\\caption(\[[^\]]*\])?\{", block)
    return " " + brace_arg(block, cm.end() - 1)[0] + ". " if cm else " "


# ---------------------------------------------------------------- structural (table-based) evidence
_Q = re.compile(r"\b(quantum|QAOA|VQE|Grover|QRC|VQC|QNN|QGAN|qubits?|annealing|annealer)\b", re.I)
_C = [re.compile(p, re.I) for p in LEXICON["baseline_named"] + LEXICON["baseline_generic"]]
_N = [re.compile(p, re.I) for p in LEXICON["baseline_naive"]]
_COST = [re.compile(p, re.I) for p in LEXICON["cost_unit"] + [r"\btime\b", r"\bqueries\b", r"\bshots\b", r"\bevaluations\b", r"\biterations\b"]]
_SPREAD = re.compile(r"±|\bstd\b|standard dev|\bsd\b|\bvariance\b|\bCI\b", re.I)


def structural_evidence(tables):
    """0 none | 1 table with quantum + naive baseline rows | 2 quantum + competitive classical rows |
       3 as 2, plus a cost-unit column/caption and spread (+/-, std) in the same table"""
    best = 0
    for tb in tables:
        rows = tb["rows"]
        labels = [r[0] for r in rows if r] + (rows[0] if rows else []) + [tb["caption"]]
        txt = " ".join(" ".join(r) for r in rows) + " " + tb["caption"]
        quantum = any(_Q.search(x) for x in labels)
        comp = any(rx.search(x) for rx in _C for x in labels)
        naive = any(rx.search(x) for rx in _N for x in labels)
        cost = any(rx.search(" ".join(rows[0]) + " " + tb["caption"]) for rx in _COST) if rows else False
        spread = bool(_SPREAD.search(txt))
        s = 0
        if quantum and comp: s = 3 if (cost and spread) else 2
        elif quantum and naive: s = 1
        best = max(best, s)
    return best


def srcdoc_from_json(paper_id, j):
    d = SrcDoc(paper_id, j["title"], j["abstract"], [tuple(x) for x in j["sections"]], j["tables"], j.get("n_cites", 0))
    d.parse_ok = j["status"] == "ok"
    return d

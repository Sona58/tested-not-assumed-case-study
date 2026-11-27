"""
Deterministic rule-based coder implementing ../CODEBOOK.md.

 Variable 2  comparative_language  (0/1/2)  from title + abstract (+ introduction/conclusion windows)
 Variable 3  comparative_evidence  (0-3)    from the results zone of the body text
 Variable 1  primary_category      (1-5)    ordered decision list (exploratory)
 Derived     slippage, justified

Every decision stores the sentence(s) that triggered it (the audit trail).
"""
import re
from lexicon import LEXICON, LEX_VERSION

DEFAULT_CFG = dict(
    lang_scope="edges",        # 'abstract' | 'edges' (abstract + first 40 and last 30 body sentences)
    negation=True,             # discard sentences containing negation cues
    hedge=True,                # hedged sentences count as 'implied', not 'explicit'
    baseline_scope="loose",    # 'strict' (named algorithms only) | 'loose' (+ generic 'classical X')
    window=3,                  # +/- sentences searched for cost unit and repeated runs
    zone=(0.20, 0.92),         # fraction of body used as the results zone
    intro_k=40, concl_k=30,
)

# --------------------------------------------------------------------------- text handling
_PROTECT = [r"e\.g\.", r"i\.e\.", r"et al\.", r"Figs?\.", r"Eqs?\.", r"Sec\.", r"vs\.", r"No\.", r"approx\.", r"cf\.", r"Ref\.", r"Tab\."]


def clean_text(raw):
    t = (raw.replace("\ufb01", "fi").replace("\ufb02", "fl").replace("\ufb00", "ff")
            .replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"'))
    t = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", " ", t)
    # drop the reference list (last 'References'/'Bibliography' heading in the final half)
    cut = None
    for m in re.finditer(r"\n\s*(references|bibliography)\s*\n", t, re.I):
        if m.start() > 0.5 * len(t):
            cut = m.start()
    if cut:
        t = t[:cut]
    t = re.sub(r"(\w)-\n(\w)", r"\1\2", t)
    return re.sub(r"\s+", " ", t).strip()


def split_sentences(text):
    t = text
    for p in _PROTECT:
        t = re.sub(p, lambda m: m.group(0).replace(".", "\u00a7"), t)
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9(\[\"])", t)
    return [s.replace("\u00a7", ".").strip() for s in parts if len(s.strip()) > 20]


class Doc:
    def __init__(self, paper_id, title, abstract, fulltext):
        self.id, self.title, self.abstract = paper_id, title, abstract
        self.ta_sents = split_sentences(title + ". " + abstract)
        self.body = split_sentences(clean_text(fulltext))
        self.n = len(self.body)


# --------------------------------------------------------------------------- coder
class Coder:
    def __init__(self, lex=None, cfg=None):
        self.lex = lex or LEXICON
        self.cfg = {**DEFAULT_CFG, **(cfg or {})}
        self.rx = {k: [re.compile(p, re.I) for p in v] for k, v in self.lex.items()}

    def hits(self, group, s):
        return [m.group(0) for r in self.rx.get(group, []) if (m := r.search(s))]

    # ---- Variable 2
    def language(self, d):
        c = self.cfg
        scope = list(d.ta_sents)
        if c["lang_scope"] == "edges":
            scope += d.body[:c["intro_k"]] + d.body[-c["concl_k"]:] if d.n else []
        level, trace = 0, []
        for s in scope:
            adv = self.hits("adv_term", s)
            if not adv:
                continue
            if c["negation"] and self.hits("negation", s):
                continue
            explicit = (self.hits("comparator", s) and self.hits("own_result", s)
                        and not (c["hedge"] and self.hits("hedge", s)))
            lv = 2 if explicit else 1
            level = max(level, lv)
            trace.append(dict(level=lv, sentence=s[:260], matched=adv[:3]))
        return level, trace

    # ---- Variable 3
    def _baseline_hits(self, s):
        h = self.hits("baseline_named", s)
        if self.cfg["baseline_scope"] == "loose":
            h += self.hits("baseline_generic", s)
        return h

    def evidence(self, d):
        c = self.cfg
        lo, hi = int(c["zone"][0] * d.n), int(c["zone"][1] * d.n)
        zone = d.body[lo:hi]
        comp_idx, naive_idx = [], []
        for i, s in enumerate(zone):
            if not self.hits("comparison_cue", s) or self.hits("cite_marker", s):
                continue
            if self._baseline_hits(s):
                comp_idx.append(i)
            elif self.hits("baseline_naive", s):
                naive_idx.append(i)
        trace = []
        score = 0
        if comp_idx:
            score = 2
            for i in comp_idx:
                ctx = zone[max(0, i - c["window"]): i + c["window"] + 1]
                cost = [h for s in ctx for h in self.hits("cost_unit", s)]
                rep = [h for s in ctx for h in self.hits("repeat", s)]
                trace.append(dict(sentence=zone[i][:260], baseline=self._baseline_hits(zone[i])[:3],
                                  cost_unit=cost[:3], repeats=rep[:3]))
                if cost and rep:
                    score = 3
        elif naive_idx or any(self.hits("complexity_arg", s) for s in d.body):
            score = 1
            for i in naive_idx[:3]:
                trace.append(dict(sentence=zone[i][:260], naive=self.hits("baseline_naive", zone[i])[:3]))
        return score, trace

    # ---- Variable 1 (exploratory)
    def primary(self, d, ev):
        ta = " ".join(d.ta_sents)
        ta_compare = any(self._baseline_hits(s) and self.hits("comparison_cue", s) and not self.hits("cite_marker", s) for s in d.ta_sents)
        if ev >= 2 and ta_compare:
            return 5, "comparison with a classical method reported and stated in abstract"
        if self.hits("cue_release", ta) and self.hits("cue_release_verb", ta):
            return 3, "tool/framework release cue in title/abstract"
        if self.hits("cue_process", ta) and not self.hits("cue_impl", ta):
            return 4, "process/aesthetic cue without implementation cue in title/abstract"
        if self.hits("cue_impl", ta):
            return 2, "implementation/demonstration cue in title/abstract"
        return 1, "default: formulation"

    def code(self, d):
        lang, lt = self.language(d)
        ev, et = self.evidence(d)
        cat, why = self.primary(d, ev)
        return dict(paper_id=d.id, primary_category=cat, comparative_language=lang, comparative_evidence=ev,
                    slippage=int(lang >= 1 and ev <= 1),                 # broad: implied or explicit comparative language
                    slippage_explicit=int(lang == 2 and ev <= 1),        # strict: explicit comparative claim only
                    justified=int(lang >= 1 and ev == 3),
                    trace=dict(language=lt, evidence=et, category=why, lexicon=LEX_VERSION, n_body_sentences=d.n))

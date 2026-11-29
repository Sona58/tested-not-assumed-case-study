"""
Coder v1.2 (proposed). Subclass of the frozen v1.1 coder; see lexicon_v12.py for what changed and why.
Also accepts documents parsed from LaTeX source (latex_source.SrcDoc), which carry section-based zones:
  d.lang_scope_sents  : introduction + conclusion sentences      d.evidence_sents : method + results sentences
If these attributes are absent (PDF text), the same position windows as v1.1 are used.
"""
import re
from coder import Coder, Doc, clean_text, split_sentences
from lexicon_v12 import LEXICON_V12, LEX_VERSION


def alpha_fraction(s):
    return sum(c.isalpha() for c in s) / max(1, len(s))


class CoderV12(Coder):
    def __init__(self, lex=None, cfg=None):
        super().__init__(lex=lex or LEXICON_V12, cfg=cfg)

    def language(self, d):
        c = self.cfg
        scope = list(d.ta_sents)
        extra = getattr(d, "lang_scope_sents", None)
        if c["lang_scope"] == "edges":
            scope += extra if extra is not None else (d.body[:c["intro_k"]] + d.body[-c["concl_k"]:] if d.n else [])
        level, trace = 0, []
        for s in scope:
            adv = self.hits("adv_term", s)
            if not adv or self.hits("cite_marker", s) or self.hits("background_cue", s) or not self.hits("own_work", s):
                continue
            if c["negation"] and self.hits("negation", s):
                continue
            comp = self.hits("comparator", s) or self.hits("baseline_named", s)
            explicit = comp and self.hits("own_result", s) and not (c["hedge"] and self.hits("hedge", s))
            lv = 2 if explicit else 1
            level = max(level, lv)
            trace.append(dict(level=lv, sentence=s[:260], matched=adv[:3]))
        return level, trace

    def _usable_comparison(self, s):
        return (self.hits("comparison_cue", s) and not self.hits("cite_marker", s) and not self.hits("negation", s)
                and alpha_fraction(s) >= 0.6 and len(s) <= 600)

    def evidence(self, d):
        c = self.cfg
        zone = getattr(d, "evidence_sents", None)
        if zone is None:
            lo, hi = int(c["zone"][0] * d.n), int(c["zone"][1] * d.n); zone = d.body[lo:hi]
        comp_idx, naive_idx = [], []
        for i, s in enumerate(zone):
            if not self._usable_comparison(s):
                continue
            if self._baseline_hits(s): comp_idx.append(i)
            elif self.hits("baseline_naive", s): naive_idx.append(i)
        trace, score = [], 0
        if comp_idx:
            score = 2
            for i in comp_idx:
                ctx = zone[max(0, i - c["window"]): i + c["window"] + 1]
                cost = [h for s in ctx for h in self.hits("cost_unit", s)]
                rep = [h for s in ctx for h in self.hits("repeat", s)]
                trace.append(dict(sentence=zone[i][:260], baseline=self._baseline_hits(zone[i])[:3], cost_unit=cost[:3], repeats=rep[:3]))
                if cost and rep: score = 3
        elif naive_idx or any(self.hits("complexity_arg", s) for s in d.body):
            score = 1
            for i in naive_idx[:3]:
                trace.append(dict(sentence=zone[i][:260], naive=self.hits("baseline_naive", zone[i])[:3]))
        return score, trace

    def domain_density(self, d):
        """creative-domain terms per 1000 body words (full text, references excluded)"""
        words = sum(len(s.split()) for s in d.body)
        n = sum(len(self.hits("domain_terms", s)) for s in d.body)
        return 1000.0 * n / max(1, words)

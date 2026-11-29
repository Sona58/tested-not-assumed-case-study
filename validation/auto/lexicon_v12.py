"""
Lexicon v1.2 (PROPOSED, derived from the audit of corpus run 1; it must be tested on papers NOT in run 1).
v1.1 (lexicon.py) stays frozen exactly as pre-registered. Changes relative to v1.1, each motivated by an audited error:
  negation        + disclaimer/doubt cues ('instead of', 'unclear', 'not feasible', 'prevent', ...)       (audit: Arya; Hirai; Consensus ranking)
  background_cue  NEW: statements about what others believe/claim                                          (audit: QNLG; Miranda; Anadol anecdote)
  own_work        NEW: first-person / 'this paper' / 'the proposed X' subject required for any language code (audit: background sentences)
  own_result      allows up to two words ('our quantum algorithm')                                         (audit: missed explicit claim)
Evidence variable: negation filter, garbled-sentence filter (see coder_v12.py).
"""
import copy
from lexicon import LEXICON

LEX_VERSION = "1.2-proposed"
LEXICON_V12 = copy.deepcopy(LEXICON)
LEXICON_V12["negation"] += [r"\binstead of\b", r"\bunclear\b", r"\bremain(s)? (before|until)\b", r"\bprevent\w*",
                            r"\bnot (feasible|possible)\b", r"\bunable\b", r"\bdoubt\w*", r"\bunknown\b"]
LEXICON_V12["background_cue"] = [
    r"\bit is (widely |generally |commonly )?(believed|argued|known|expected|thought)\b",
    r"\b(has|have) been (argued|claimed|reported)\b", r"\bresearchers\b", r"\bsome authors\b",
    r"\brace (toward|to|for)\b", r"\bprospects? of\b",
]
LEXICON_V12["own_work"] = [
    r"\b(we|our|us)\b",
    r"\b(this|the present|the current) (paper|work|study|chapter|article|manuscript|approach|method|algorithm|system|pipeline|framework|model)\b",
    r"\b(the )?(proposed|presented|introduced|developed) (\w+ ){0,2}(method|approach|algorithm|system|model|circuit|framework|pipeline)\b",
]
LEXICON_V12["own_result"] = [
    r"\b(our|the proposed) (\w+ ){0,2}(method|approach|algorithm|system|model|circuit|framework|implementation|results?)\b",
    r"\bwe (show|demonstrate|find|found|observe\w*|achiev\w*|obtain\w*|report|confirm|measure\w*|compare\w*)\b",
    r"\b(results?|experiments?) (show|demonstrate|indicate|reveal|confirm|suggest)\b",
]
# creative-domain density gate (full text): used to decide whether a paper is about a creative application
LEXICON_V12["domain_terms"] = [
    r"\bmusic\w*", r"\bmelod\w+", r"\brhythm\w*", r"\bchords?\b", r"\bsongs?\b", r"\baudio\b", r"\bsound\w*", r"\bsonif\w+",
    r"\binstruments?\b", r"\bartists?\b", r"\bartistic\b", r"\bartworks?\b", r"\bpaint\w*", r"\bpoems?\b", r"\bpoetry\b",
    r"\bgames?\b", r"\bcreativ\w+", r"\bgenerative art\b", r"\bcompos(er|ers|ition of music)\b",
]

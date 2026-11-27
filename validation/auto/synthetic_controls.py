"""
Implementation-correctness test of the coder on programmatically generated documents whose correct
codes are known BY CONSTRUCTION (full factorial design). Not a validity test: it checks that the
implemented rules behave as the codebook specifies.
"""
import itertools, sys
from coder import Coder, Doc

FILL = [f"Section filler sentence number {i} describes an unrelated neutral statement about the study." for i in range(120)]
LANG = {  # key -> (sentence placed in the abstract, expected level)
    "none":      ("We describe a musical generation system built on a quantum circuit.", 0),
    "implied":   ("Grover's algorithm offers a quadratic speed-up for unstructured search.", 1),
    "explicit":  ("Our method outperforms the classical baseline in generation quality.", 2),
    "hedged":    ("Our method may outperform the classical baseline in generation quality.", 1),
    "negated":   ("We do not claim any speed-up over classical methods.", 0),
}
BASE = {  # key -> sentence in results zone, expected baseline class
    "none": None,
    "complexity": ("In theory the algorithm gives a quadratic speed-up in the number of queries.", "complexity"),
    "naive": ("We compare our results with a random baseline in Table 2.", "naive"),
    "competitive": ("We compare our results with simulated annealing in Table 2.", "competitive"),
}
COST = "The comparison counts the number of oracle calls for both methods."
REP = "All values are averaged over 20 runs with different seeds."


def build(lang, base, cost, rep, far):
    abstract = LANG[lang][0]
    body = list(FILL)
    pos = 60
    if BASE[base]:
        body[pos] = BASE[base][0]
        off = 40 if far else 1          # 'far' places cost/repeat statements beyond the +/-3 window
        if cost: body[pos + off if not far else pos + off] = COST
        if rep: body[pos + off + 1] = REP
    return Doc("synthetic", "A musical generation system", abstract, " ".join(body))


def expected(lang, base, cost, rep, far):
    ev = {"none": 0, "complexity": 1, "naive": 1, "competitive": 2}[base]
    if base == "competitive" and cost and rep and not far:
        ev = 3
    return LANG[lang][1], ev


def run():
    coder = Coder()
    n = ok = 0
    bad = []
    for lang, base, cost, rep, far in itertools.product(LANG, BASE, (0, 1), (0, 1), (0, 1)):
        if base != "competitive" and (cost or rep or far):
            continue
        res = coder.code(build(lang, base, cost, rep, far))
        exp = expected(lang, base, cost, rep, far)
        got = (res["comparative_language"], res["comparative_evidence"])
        n += 1; ok += got == exp
        if got != exp:
            bad.append((lang, base, cost, rep, far, exp, got))
    print(f"synthetic factorial controls: {ok}/{n} documents coded exactly as specified")
    for b in bad[:10]:
        print("  MISMATCH", b)
    return ok, n


if __name__ == "__main__":
    ok, n = run()
    sys.exit(0 if ok == n else 1)

"""
Lexicon for the automated claim coder (version-pinned; changing any pattern = new version).
All patterns are case-insensitive regular expressions. They implement the definitions in ../CODEBOOK.md.
Written from the codebook BEFORE the corpus was retrieved. v1.0 -> v1.1: refined after a development
check on the authors' own manuscript and the synthetic controls (cite-marker exclusion replaces a
first-person requirement; wider repeat/cost patterns). No corpus paper was used for any refinement.
"""
LEX_VERSION = "1.1"

LEXICON = {
    # ---- comparative language (Variable 2) ----
    "adv_term": [
        r"\bspeed-?\s?ups?\b", r"\bspeed advantage\b", r"\bquantum advantage\b", r"\bquantum supremacy\b",
        r"\bout-?perform\w*", r"\bfaster than\b", r"\bmore efficient than\b", r"\bbetter than\b",
        r"\bsuperior (to|performance)\b", r"\badvantage over\b", r"\bquantum parallelism\b",
        r"\b(exponential|quadratic|polynomial)(ly)? (speed-?up|faster|advantage|improvement)\b",
        r"\bproven (speed-?up|advantage)\b",
    ],
    "comparator": [
        r"\bclassical\b", r"\bconventional\b", r"\btraditional\b", r"\bbaselines?\b",
        r"\bstate[- ]of[- ]the[- ]art\b", r"\bnon-quantum\b", r"\bdigital computers?\b",
    ],
    "hedge": [
        r"\b(may|might|could|would|potential(ly)?|promis\w+|future|in principle|theoretical(ly)?|possible|possibility)\b",
        r"\b(aim\w*|hope\w*|envisag\w*|expect\w*|anticipat\w*|suggest\w*)\b",
    ],
    "negation": [
        r"\b(not|no|never|neither|nor|cannot|without|fail\w*)\b", r"n't\b", r"\brather than\b",
    ],
    "own_result": [
        r"\b(our|the proposed) (method|approach|algorithm|system|model|circuit|framework|implementation|results?)\b",
        r"\bwe (show|demonstrate|find|found|observe\w*|achiev\w*|obtain\w*|report|confirm|measure\w*|compare\w*)\b",
        r"\b(results?|experiments?) (show|demonstrate|indicate|reveal|confirm|suggest)\b",
    ],
    # ---- comparative evidence (Variable 3) ----
    "baseline_named": [   # named competitive classical methods
        r"\bsimulated annealing\b", r"\btabu\b", r"\bgenetic algorithms?\b", r"\bgreedy\b", r"\bbacktracking\b",
        r"\bconstraint (programming|satisfaction|solver)\b", r"\bSAT solvers?\b", r"\bbranch[- ]and[- ]bound\b",
        r"\bgurobi\b", r"\bcplex\b", r"\bdynamic programming\b", r"\bhill[- ]climb\w*", r"\bparticle swarm\b",
        r"\bant colony\b", r"\bmarkov (chain|model)s?\b", r"\bLSTMs?\b", r"\bRNNs?\b", r"\btransformers?\b",
        r"\bGANs?\b", r"\bVAEs?\b", r"\bconvolutional neural\b",
    ],
    "baseline_generic": [  # generic 'classical X' (included only in the default / loose specification)
        r"\bclassical (method|algorithm|solver|heuristic|counterpart|baseline|approach|computer|neural network|machine learning|model)s?\b",
    ],
    "baseline_naive": [
        r"\brandom (sampling|search|guess\w*|baseline|assignment|selection|choice)\b", r"\buniform(ly)? random\b",
        r"\bnaive\b", r"\bbrute[- ]force\b", r"\bexhaustive (search|enumeration)\b",
    ],
    "comparison_cue": [
        r"\bcompar\w+", r"\bversus\b", r"\bvs\.?\b", r"\bagainst\b", r"\bbaselines?\b", r"\bbenchmark\w*",
        r"\brelative to\b", r"\bout-?perform\w*", r"\bthan\b",
    ],
    "cite_marker": [r"\[\d+(?:[,\u2013-]\s*\d+)*\]", r"\bet al\.", r"\((?:[A-Z][A-Za-z-]+(?: and [A-Z][A-Za-z-]+)?,? \d{4}[a-z]?)\)"],
    "complexity_arg": [
        r"\bO\s?\(\s?(√|sqrt)", r"\bquadratic(ally)? (speed-?up|faster)", r"\bproven (speed-?up|advantage)",
        r"\bexponential speed-?up", r"(√|sqrt)\s?\(?N\)?",
    ],
    "cost_unit": [
        r"\b(oracle|function|objective|circuit|energy) (calls?|queries|evaluations?)\b",
        r"\bnumber of (queries|shots|iterations|gates|circuit evaluations|function evaluations|oracle calls)\b",
        r"\b(wall[- ]?clock|runtime|run time|CPU time|execution time|time[- ]to[- ]solution|computation(al)? time|training time)\b",
        r"\b(gate count|circuit depth|CNOT count)\b", r"\bFLOPs?\b", r"\b(elementary|basic) (checks?|operations?|steps?)\b",
        r"\b\d[\d,]* shots\b",
    ],
    "repeat": [
        r"\b(averag\w+|mean) (over|of) \d+",
        r"\b\d+ (independent |random |different |fixed )?(runs|trials|seeds|repetitions|repeats|experiments|orderings|restarts|initiali[sz]ations)\b",
        r"\b(fixed|different|multiple|independent) (random )?seeds?\b", r"\bseeded\b", r"\brepeated (for|across|over) \d+",
        r"\b(standard deviation|std\.? ?dev|confidence interval|error bars?|standard error)\b", r"±|\+/-",
        r"\brandom seeds?\b",
    ],
    # ---- primary category cues (Variable 1; exploratory) ----
    "cue_release": [
        r"\b(open[- ]source|toolkit|library|package|framework|software|platform|plugin|interface|instrument|application)\b",
    ],
    "cue_release_verb": [r"\b(present\w*|introduc\w*|releas\w*|provid\w*|develop\w*|available|open[- ]source)\b"],
    "cue_process": [
        r"\b(aesthetic\w*|philosoph\w*|conceptual|perception|artistic|creative process|compositional (lens|approach|process)|metaphor\w*|poetic|speculat\w*|perspective|quantum art)\b",
    ],
    "cue_impl": [
        r"\b(implement\w*|experiment\w*|simulat\w*|IBM|Qiskit|PennyLane|Cirq|D-?Wave|hardware|quantum computer|generated|demonstrat\w*|case study|proof[- ]of[- ]concept|prototype)\b",
    ],
}

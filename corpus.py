"""
Corpus and transition-matrix construction.

Bol-to-bol transition statistics derived from the canonical theka corpus
for 9 standard taals (Lipiczky 1985), used to build the transition/cost
matrix T_jk referenced in the manuscript's Case Study I.
"""
import numpy as np
from collections import defaultdict

canonical_theka_by_taal = {
    "Teentaal": {
        "beats": 16, "vibhag_structure": [4, 4, 4, 4],
        "sam": 0, "khali": 8,
        "theka": ["Dha","Dhin","Dhin","Dha","Dha","Dhin","Dhin","Dha",
                  "Na","Tin","Tin","Na","Dha","Tin","Dhin","Dha"]
    },
    "Ektal": {
        "beats": 12, "vibhag_structure": [2,2,2,2,2,2],
        "sam": 0, "khali": 6,
        "theka": ["Dhin","Dhin","Dha","Ge","Ti","Na","Ke","Ta",
                  "Dhin","Ge","Na","Tin"]
    },
    "Jhaptal": {
        "beats": 10, "vibhag_structure": [2,3,2,3],
        "sam": 0, "khali": 5,
        "theka": ["Dhin","Na","Dhin","Dhin","Na","Tin","Na","Dhin","Dhin","Na"]
    },
    "Rupak": {
        "beats": 7, "vibhag_structure": [3,2,2],
        "sam": 0, "khali": None,  # Rupak has no khali; sam itself is light
        "theka": ["Tin","Tin","Na","Dhin","Na","Dhin","Na"]
    },
    "Dadra": {
        "beats": 6, "vibhag_structure": [3,3],
        "sam": 0, "khali": 3,
        "theka": ["Dha","Dhin","Na","Na","Ti","Na"]
    },
    "Keherwa": {
        "beats": 8, "vibhag_structure": [4,4],
        "sam": 0, "khali": None,
        "theka": ["Dha","Ge","Na","Ti","Na","Ke","Dhin","Na"]
    },
    "Deepchandi": {
        "beats": 14, "vibhag_structure": [3,4,3,4],
        "sam": 0, "khali": 7,
        "theka": ["Dha","Dhin","Na","Dha","Tin","Na","Ke","Tin",
                  "Dhin","Na","Dhin","Na","Na","Tin"]
    },
    "Dhamar": {
        "beats": 14, "vibhag_structure": [5,2,3,4],
        "sam": 0, "khali": 5,
        "theka": ["Ke","Dhin","Ta","Dhin","Ta","Dha","-","Ge",
                  "Ti","Ta","-","Dha"]
    },
    "Jhumra": {
        "beats": 14, "vibhag_structure": [3,4,3,4],
        "sam": 0, "khali": 7,
        "theka": ["Dhin","-","Dha","Ti","Na","-","Tin","Na",
                  "-","Ke","Ta","Dhin","Na","-","Dha","Ge"]
    },
}

RESONANT_BOLS = {"Dha", "Dhin", "Ge", "Ke"}     # bass/resonant strokes
NON_RESONANT_BOLS = {"Na", "Tin", "Ta", "Ti", "-"}  # closed/open slaps, silence


def build_global_vocabulary():
    vocab = set()
    for entry in canonical_theka_by_taal.values():
        vocab.update(entry["theka"])
    vocab.discard("-")
    vocab = sorted(vocab) + ["-"]
    return vocab


def build_transition_matrix(vocab):
    """Bigram frequency -> cost matrix. Frequent transitions get negative
    (favourable) cost, rare/unseen transitions get positive (penalised) cost.
    This is the corpus-derived analogue of T_{j,k} in the manuscript,
    built from the 9-taal theka corpus (Lipiczky 1985)."""
    counts = defaultdict(int)
    total_transitions = 0
    for entry in canonical_theka_by_taal.values():
        theka = entry["theka"]
        for i in range(len(theka) - 1):
            counts[(theka[i], theka[i + 1])] += 1
            total_transitions += 1

    idx = {b: i for i, b in enumerate(vocab)}
    M = len(vocab)
    T = np.zeros((M, M))
    counts = {k: v for k, v in counts.items() if k[0] in idx and k[1] in idx}
    max_count = max(counts.values()) if counts else 1
    for (a, b), c in counts.items():
        # Normalise into [-1, 0]: most frequent transition -> -1 (most favourable)
        T[idx[a], idx[b]] = -1.0 * (c / max_count)
    # Unseen transitions default to a small positive (unfavourable) cost
    for a in vocab:
        for b in vocab:
            if counts.get((a, b), 0) == 0:
                T[idx[a], idx[b]] = 0.4
    return T, counts, total_transitions


if __name__ == "__main__":
    vocab = build_global_vocabulary()
    print("Global vocabulary (%d symbols):" % len(vocab), vocab)
    T, counts, total = build_transition_matrix(vocab)
    print("\nTotal bigram observations in corpus:", total)
    print("\nTransition cost matrix T_jk:")
    print("      " + " ".join(f"{b:>6s}" for b in vocab))
    for i, b in enumerate(vocab):
        print(f"{b:>6s} " + " ".join(f"{T[i,j]:6.2f}" for j in range(len(vocab))))

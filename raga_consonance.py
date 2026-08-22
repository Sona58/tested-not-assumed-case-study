"""
Raga swara-consonance as Max-Cut.

Grounding: just-intonation ratios for the 12 semitone positions used in
Hindustani theory (standard reduction of the 22-shruti system), and Euler's
1739 "gradus suavitatis" (degree of sweetness) as a principled, historical,
non-arbitrary dissonance metric -- not invented weights.

Euler's formula: for a ratio p/q in lowest terms, factor the product p*q
into primes with multiplicity; gradus = 1 + sum(prime - 1 for each prime
factor, counted with multiplicity). Lower gradus = more consonant.

We build a raga's note-graph, weight edges by dissonance (gradus), and pose:
partition the notes into two groups (e.g. "co-emphasizable" vs not) so as
to MAXIMIZE the total dissonance cut between groups -- i.e. keep dissonant
pairs separated -- a literal, musically-motivated Max-Cut instance.
"""
from sympy import factorint
from fractions import Fraction
import itertools
import numpy as np

# just-intonation ratios relative to Sa, standard Hindustani reduction
RATIOS = {
    "Sa": Fraction(1, 1), "re": Fraction(16, 15), "Re": Fraction(9, 8),
    "ga": Fraction(6, 5), "Ga": Fraction(5, 4), "Ma": Fraction(4, 3),
    "Ma#": Fraction(45, 32), "Pa": Fraction(3, 2), "dha": Fraction(8, 5),
    "Dha": Fraction(5, 3), "ni": Fraction(9, 5), "Ni": Fraction(15, 8),
}

# Raga Yaman: Sa Re Ga Ma# Pa Dha Ni (all shuddha except tivra Ma)
RAGA_YAMAN = ["Sa", "Re", "Ga", "Ma#", "Pa", "Dha", "Ni"]


def gradus_suavitatis(ratio: Fraction) -> int:
    p, q = ratio.numerator, ratio.denominator
    n = p * q
    factors = factorint(n)
    return 1 + sum((prime - 1) * mult for prime, mult in factors.items())


def build_consonance_graph(notes):
    n = len(notes)
    W = np.zeros((n, n))
    for i, j in itertools.combinations(range(n), 2):
        r1, r2 = RATIOS[notes[i]], RATIOS[notes[j]]
        interval = r1 / r2 if r1 > r2 else r2 / r1
        # reduce interval within one octave for a fair comparison
        while interval >= 2:
            interval /= 2
        g = gradus_suavitatis(Fraction(interval))
        W[i, j] = W[j, i] = g
    return W


if __name__ == "__main__":
    notes = RAGA_YAMAN
    W = build_consonance_graph(notes)
    print("Raga Yaman note-pair dissonance (Euler gradus suavitatis, lower = more consonant):")
    print("     " + " ".join(f"{n:>5s}" for n in notes))
    for i, n in enumerate(notes):
        print(f"{n:>4s} " + " ".join(f"{W[i,j]:5.0f}" for j in range(len(notes))))

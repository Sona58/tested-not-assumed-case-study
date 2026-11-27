"""
Classical baselines for Case Study II (Max-Cut on the Raga Yaman consonance graph).

 - exact brute-force optimum (2^7 = 128 partitions)
 - uniform random assignment (expected value, and best-of-B random samples)
 - simulated annealing (SA): same algorithm/parameters as in the original study
   (linear cooling from T0 = 10, single bit-flip moves, 8 restarts x 15000 steps),
   now run over many fixed seeds and also at much smaller evaluation budgets,
   so that it can be compared with QAOA on an equal-cost footing.

Cost unit used throughout: one evaluation of the cut objective for one candidate
partition ("objective evaluation").
"""
import itertools, random
import numpy as np
from raga_consonance import build_consonance_graph, RAGA_YAMAN

W = build_consonance_graph(RAGA_YAMAN)
n = len(RAGA_YAMAN)


def cut_value(assignment, W=W):
    total = 0.0
    for i in range(len(assignment)):
        for j in range(i + 1, len(assignment)):
            if assignment[i] != assignment[j]:
                total += W[i][j]
    return total


ALL_CUTS = np.array([cut_value(b) for b in itertools.product([0, 1], repeat=n)])
OPT = ALL_CUTS.max()


def sa_maxcut(n_iters=15000, n_restarts=8, seed=0, T0=10.0):
    """Original SA (linear cooling). Returns best final cut value over restarts."""
    rng = random.Random(seed)
    best_overall = -1
    for _ in range(n_restarts):
        a = [rng.randint(0, 1) for _ in range(n)]
        cur = cut_value(a)
        for it in range(n_iters):
            T = T0 * (1 - it / n_iters)
            i = rng.randrange(n)
            a[i] ^= 1
            new = cut_value(a)
            if new >= cur or rng.random() < np.exp(-(cur - new) / max(T, 1e-6)):
                cur = new
            else:
                a[i] ^= 1
        best_overall = max(best_overall, cur)
    return best_overall


def random_search(budget, seed):
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(ALL_CUTS), size=budget)
    return ALL_CUTS[idx].max()


if __name__ == "__main__":
    print(f"n = {n}, exact optimum = {OPT}, #optimal partitions = {(ALL_CUTS == OPT).sum()}")
    print(f"uniform-random partition: expected cut = {ALL_CUTS.mean():.1f} "
          f"({100 * ALL_CUTS.mean() / OPT:.1f}% of optimum)")

    N_SEEDS = 50
    print(f"\n[A] Original SA configuration (8 restarts x 15000 steps = {8 * 15000 + 8} evaluations), "
          f"{N_SEEDS} seeds")
    res = np.array([sa_maxcut(seed=s) for s in range(N_SEEDS)])
    print(f"    reaches exact optimum in {(res == OPT).sum()}/{N_SEEDS} seeds; "
          f"mean = {100 * res.mean() / OPT:.1f}% of optimum")

    print(f"\n[B] Budget sweep (1 SA run, linear cooling) vs best-of-B random search, 200 seeds each")
    print(f"    {'evaluations':>11s} | {'SA: P(optimum)':>14s} {'SA: mean %opt':>13s} | "
          f"{'random: P(optimum)':>18s} {'random: mean %opt':>17s}")
    for B in [10, 20, 40, 80, 160, 320, 640]:
        sa = np.array([sa_maxcut(n_iters=B - 1, n_restarts=1, seed=1000 + s) for s in range(200)])
        rs = np.array([random_search(B, 5000 + s) for s in range(200)])
        print(f"    {B:11d} | {(sa == OPT).mean():14.2f} {100 * sa.mean() / OPT:13.1f} | "
              f"{(rs == OPT).mean():18.2f} {100 * rs.mean() / OPT:17.1f}")

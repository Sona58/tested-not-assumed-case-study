"""
Case Study I, extended over sequence length d.

For each d the script reports, for the bol-sequence constraint-satisfaction problem:
  N, K                      search-space size and number of valid sequences
  random sampling           expected oracle calls N/K
  Grover (raw)              iterations = round(pi/4 * sqrt(N/K)); each iteration = 1 oracle call
  Grover (normalized)       raw calls x d  (one oracle call checks all d-1 transitions + end condition)
  success probability       from an exact state-vector simulation of oracle + diffusion
  backtracking              mean/SD/min/max of elementary transition checks over 50 fixed random
                            symbol orderings (seeds 0-49)

The d = 5 row reproduces Table 1 of the manuscript.
"""
import itertools, random, json, os
import numpy as np
from corpus import build_transition_matrix

vocab = ['Dha', 'Dhin', 'Na', 'Tin', '-']
M = len(vocab)
T, counts, total = build_transition_matrix(vocab)
idx = {b: i for i, b in enumerate(vocab)}
REQUIRED_END = 'Dha'


def is_valid(bols):
    if bols[-1] != REQUIRED_END:
        return False
    for i in range(len(bols) - 1):
        if bols[i] == bols[i + 1]:
            return False
        if T[idx[bols[i]], idx[bols[i + 1]]] > 0:
            return False
    return True


def grover_statevector(marked_mask):
    """Exact simulation of Grover search over all N basis states (real amplitudes suffice)."""
    N = marked_mask.size
    K = int(marked_mask.sum())
    n_iter = max(1, round((np.pi / 4) * np.sqrt(N / K)))
    psi = np.ones(N) / np.sqrt(N)
    for _ in range(n_iter):
        psi = psi.copy()
        psi[marked_mask] *= -1            # oracle
        psi = 2 * psi.mean() - psi        # diffusion (inversion about the mean)
    return n_iter, float((psi[marked_mask] ** 2).sum())


def backtracking_calls(d, seed):
    """Randomized-order depth-first search; counts elementary transition checks."""
    rng = random.Random(seed)
    calls = [0]

    def valid_next(prev, nxt):
        calls[0] += 1
        if prev is not None and prev == nxt:
            return False
        if prev is not None and T[idx[prev], idx[nxt]] > 0:
            return False
        return True

    def dfs(pos, prev, phrase):
        syms = vocab[:]
        rng.shuffle(syms)
        if pos == d:
            return phrase if phrase[-1] == REQUIRED_END else None
        for sym in syms:
            if valid_next(prev, sym):
                r = dfs(pos + 1, sym, phrase + [sym])
                if r is not None:
                    return r
        return None

    dfs(0, None, [])
    return calls[0]


def run(d, n_seeds=50):
    combos = itertools.product(vocab, repeat=d)
    mask = np.fromiter((is_valid(list(c)) for c in combos), dtype=bool, count=M ** d)
    N, K = mask.size, int(mask.sum())
    n_iter, p_succ = grover_statevector(mask)
    bt = np.array([backtracking_calls(d, s) for s in range(n_seeds)])
    return dict(d=d, N=N, K=K, random=N / K, grover_raw=n_iter, p_succ=p_succ,
                grover_norm=n_iter * d, bt_mean=bt.mean(), bt_sd=bt.std(ddof=1),
                bt_min=int(bt.min()), bt_max=int(bt.max()))


if __name__ == "__main__":
    rows = [run(d) for d in range(3, 9)]
    hdr = (f"{'d':>2} {'N':>7} {'K':>5} {'rand N/K':>9} {'Grover raw':>10} {'p_succ':>7} "
           f"{'Grover norm.':>12} {'backtracking mean (SD) [min-max]':>36} {'norm./bt':>9}")
    print(hdr); print("-" * len(hdr))
    for r in rows:
        print(f"{r['d']:>2} {r['N']:>7} {r['K']:>5} {r['random']:>9.1f} {r['grover_raw']:>10} {r['p_succ']:>7.3f} "
              f"{r['grover_norm']:>12} {r['bt_mean']:>14.2f} ({r['bt_sd']:.2f}) [{r['bt_min']}-{r['bt_max']}]"
              f"{r['grover_norm'] / r['bt_mean']:>12.2f}")

    os.makedirs("results", exist_ok=True)
    with open("results/csp_scaling.json", "w") as f: json.dump(rows, f, indent=1)

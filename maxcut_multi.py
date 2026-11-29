"""
Case Study II on many instances (extension requested by Referee 2: more detail, what generalises).

Instances: six ragas (6-7 notes), seeded random note subsets of size 8-11 (always including Sa), and all 12 swaras.
Edge weights: Euler's gradus suavitatis (raga_consonance.py). For every instance we report
  - exact optimum, number of optimal partitions, expected cut of a uniform-random partition
  - classical costs to reach the optimum: exact enumeration (2^n), random search (expected draws), simulated annealing
  - QAOA (p = 1, 2, 3; same settings as raga_maxcut_test.py; 20 seeds): expected-cut ratio, probability of sampling an
    optimal partition, circuit evaluations (training cost)
Run: python maxcut_multi.py            (about 20-30 min)       Output: results/maxcut_multi.json, results/maxcut_multi.csv
"""
import itertools, json, os, random, sys, time
import numpy as np
from raga_consonance import build_consonance_graph, RATIOS
from qiskit_optimization import QuadraticProgram
from qiskit_optimization.converters import QuadraticProgramToQubo
from qiskit_algorithms import QAOA
from qiskit_algorithms.optimizers import COBYLA
from qiskit_aer.primitives import Sampler as AerSampler

ALL = list(RATIOS)
RAGAS = {
    "Yaman": ["Sa", "Re", "Ga", "Ma#", "Pa", "Dha", "Ni"], "Bilawal": ["Sa", "Re", "Ga", "Ma", "Pa", "Dha", "Ni"],
    "Bhairav": ["Sa", "re", "Ga", "Ma", "Pa", "dha", "Ni"], "Kafi": ["Sa", "Re", "ga", "Ma", "Pa", "Dha", "ni"],
    "Todi": ["Sa", "re", "ga", "Ma#", "Pa", "dha", "Ni"], "Marwa": ["Sa", "re", "Ga", "Ma#", "Dha", "Ni"],
}


def instances():
    inst = dict(RAGAS)
    for n in (8, 9, 10, 11):
        for k in (1, 2):
            rng = np.random.default_rng(100 + 10 * n + k)
            rest = [x for x in ALL if x != "Sa"]
            pick = sorted(rng.choice(len(rest), size=n - 1, replace=False))
            inst[f"subset{n}_{k}"] = ["Sa"] + [rest[i] for i in pick]
    inst["all12"] = list(ALL)
    return inst


def all_cuts(W):
    n = W.shape[0]
    bits = ((np.arange(2 ** n)[:, None] >> np.arange(n)) & 1)       # qubit i = bit i of the integer label
    cuts = np.zeros(2 ** n)
    for i, j in itertools.combinations(range(n), 2):
        cuts += W[i, j] * (bits[:, i] != bits[:, j])
    return cuts


def sa_run(W, seed, n_iters=15000, n_restarts=8, T0=10.0):
    """Same algorithm as maxcut_classical.sa_maxcut (linear cooling, single flips), with incremental cut updates."""
    n = W.shape[0]; Wl = W.tolist(); rng = random.Random(seed); best = -1.0
    for _ in range(n_restarts):
        a = [rng.randint(0, 1) for _ in range(n)]
        cur = sum(Wl[i][j] for i in range(n) for j in range(i + 1, n) if a[i] != a[j])
        for it in range(n_iters):
            T = T0 * (1 - it / n_iters); i = rng.randrange(n)
            delta = 0.0; ai = a[i]; row = Wl[i]
            for j in range(n):
                if j != i:
                    delta += row[j] if a[j] == ai else -row[j]          # flipping i toggles each edge (i,j)
            new = cur + delta
            if new >= cur or rng.random() < np.exp(-(cur - new) / max(T, 1e-6)):
                a[i] ^= 1; cur = new
        best = max(best, cur)
    return best


def qaoa_instance(W, n_seeds, master_seed, depths=(1, 2, 3), shots=2048):
    n = W.shape[0]
    qp = QuadraticProgram()
    for i in range(n): qp.binary_var(f"x_{i}")
    lin = {f"x_{i}": 0.0 for i in range(n)}; quad = {}
    for i, j in itertools.combinations(range(n), 2):
        w = W[i, j]; lin[f"x_{i}"] += -w; lin[f"x_{j}"] += -w; quad[(f"x_{i}", f"x_{j}")] = 2 * w
    qp.minimize(linear=lin, quadratic=quad)
    op, offset = QuadraticProgramToQubo().convert(qp).to_ising()
    CUTS = all_cuts(W); opt = CUTS.max()
    def interp_run(rng, sampler, n_restarts_base=4, maxiter=150):
        prev_g = prev_b = None; hist = {}
        for p in depths:
            if p == depths[0]:
                best_val = best_pt = best_state = None; ev = 0
                for _ in range(n_restarts_base):
                    init = np.concatenate([rng.uniform(0, np.pi, p), rng.uniform(0, np.pi, p)])
                    r = QAOA(sampler=sampler, optimizer=COBYLA(maxiter=maxiter), reps=p, initial_point=init).compute_minimum_eigenvalue(op)
                    ev += r.cost_function_evals
                    if best_val is None or r.eigenvalue.real < best_val:
                        best_val, best_pt, best_state = r.eigenvalue.real, r.optimal_point, r.eigenstate
                prev_g, prev_b = best_pt[:p], best_pt[p:]; hist[p] = (best_val, best_state, ev)
            else:
                ox = np.linspace(0, 1, len(prev_g)); nx = np.linspace(0, 1, p)
                init = np.concatenate([np.interp(nx, ox, prev_g), np.interp(nx, ox, prev_b)])
                r = QAOA(sampler=sampler, optimizer=COBYLA(maxiter=maxiter), reps=p, initial_point=init).compute_minimum_eigenvalue(op)
                prev_g, prev_b = r.optimal_point[:p], r.optimal_point[p:]; hist[p] = (r.eigenvalue.real, r.eigenstate, r.cost_function_evals)
        return hist
    seeds = np.random.default_rng(master_seed).integers(0, 2 ** 31 - 1, size=n_seeds)
    out = {p: dict(ratio=[], p_opt=[], evals=[]) for p in depths}
    for seed in seeds:
        rng = np.random.default_rng(int(seed))
        sampler = AerSampler(run_options={"shots": shots, "seed_simulator": int(seed) % (2 ** 31 - 1)})
        h = interp_run(rng, sampler)
        for p in depths:
            val, state, ev = h[p]
            probs = np.zeros(2 ** n)
            for s_, pr in state.items(): probs[int(s_)] = pr
            probs /= probs.sum()
            out[p]["ratio"].append(float(-(val + offset) / opt)); out[p]["p_opt"].append(float(probs[CUTS == opt].sum()))
            out[p]["evals"].append(int(ev))
    return out


def main():
    """Resumable: finished instances are kept in results/maxcut_multi.json and skipped on re-run.
    python maxcut_multi.py [--max-seconds 240]   (re-run until it prints 'all instances done')"""
    max_s = float(sys.argv[sys.argv.index("--max-seconds") + 1]) if "--max-seconds" in sys.argv else 1e9
    t_start = time.time(); os.makedirs("results", exist_ok=True)
    path = "results/maxcut_multi.json"
    rows = json.load(open(path)) if os.path.exists(path) else []
    done = {r["instance"] for r in rows}
    for idx, (name, notes) in enumerate(instances().items()):
        if name in done: continue
        n = len(notes); N_SEEDS = 20 if n <= 9 else 10; SA_SEEDS = 10     # fewer QAOA seeds for n >= 10 (time)
        if time.time() - t_start + (150 if n >= 10 else 80) > max_s:
            print("time slice used; re-run to continue"); return
        t0 = time.time(); W = build_consonance_graph(notes)
        C = all_cuts(W); opt = C.max(); nopt = int((C == opt).sum())
        sa = np.array([sa_run(W, 1000 + s) for s in range(SA_SEEDS)])
        q = qaoa_instance(W, N_SEEDS, 42 + idx)
        row = dict(instance=name, n=n, notes=notes, optimum=float(opt), n_optimal=nopt, random_ratio=float(C.mean() / opt),
                   enumeration_evals=2 ** n, random_search_expected=2 ** n / nopt, p_opt_random=nopt / 2 ** n,
                   sa_evals=8 * 15001, sa_hit_rate=float((sa == opt).mean()), sa_mean_ratio=float(sa.mean() / opt), n_seeds=N_SEEDS, qaoa=q)
        rows.append(row)
        r1 = np.mean(q[1]["ratio"]); po = np.mean(q[1]["p_opt"])
        print(f"{name:>10} n={n:2d} opt={opt:6.1f} random={row['random_ratio']:.3f} QAOA p1={r1:.3f} P(opt)={po:.3f} "
              f"(random {row['p_opt_random']:.4f}) SA hit {row['sa_hit_rate']:.1f}  [{time.time()-t0:.0f}s]", flush=True)
        with open(path, "w") as f: json.dump(rows, f, indent=1)
    print("all instances done")


if __name__ == "__main__":
    main()

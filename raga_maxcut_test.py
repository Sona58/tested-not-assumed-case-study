import numpy as np
import itertools, json, os
from raga_consonance import build_consonance_graph, RAGA_YAMAN
from qiskit_optimization import QuadraticProgram
from qiskit_optimization.converters import QuadraticProgramToQubo
from qiskit_algorithms import QAOA
from qiskit_algorithms.optimizers import COBYLA
from qiskit_aer.primitives import Sampler as AerSampler

notes = RAGA_YAMAN
W = build_consonance_graph(notes)
n = len(notes)


def brute_force_maxcut(W):
    n = W.shape[0]
    best_cut, best_assign = -1, None
    for bits in itertools.product([0, 1], repeat=n):
        cut = sum(W[i, j] for i in range(n) for j in range(i + 1, n) if bits[i] != bits[j])
        if cut > best_cut:
            best_cut, best_assign = cut, bits
    return best_cut, best_assign


best_cut, best_assign = brute_force_maxcut(W)
print(f"Exact classical optimum (brute force, {2**n} configurations): cut value = {best_cut}")
print(f"  Optimal partition: {dict(zip(notes, best_assign))}")

qp = QuadraticProgram()
for i in range(n):
    qp.binary_var(f"x_{i}")
linear = {f"x_{i}": 0.0 for i in range(n)}
quadratic = {}
for i, j in itertools.combinations(range(n), 2):
    w = W[i, j]
    linear[f"x_{i}"] += -w
    linear[f"x_{j}"] += -w
    quadratic[(f"x_{i}", f"x_{j}")] = quadratic.get((f"x_{i}", f"x_{j}"), 0.0) + 2 * w
qp.minimize(linear=linear, quadratic=quadratic)

conv = QuadraticProgramToQubo()
qubo = conv.convert(qp)
op, offset = qubo.to_ising()
print(f"\nQUBO built: {len(qubo.variables)} qubits, {len(op)} Pauli terms")


def interp_run(depths, rng, sampler, n_restarts_base=4, maxiter=150):
    """One seeded QAOA run across depths with warm-started (interpolated) initial
    points. Returns, per depth: best energy, the final sampled distribution
    (eigenstate), and the number of circuit evaluations spent at that stage."""
    prev_g, prev_b = np.array([]), np.array([])
    history = {}
    for p in depths:
        if p == depths[0]:
            best_val, best_pt, best_state, stage_evals = None, None, None, 0
            for r in range(n_restarts_base):
                init = np.concatenate([rng.uniform(0, np.pi, p), rng.uniform(0, np.pi, p)])
                qaoa = QAOA(sampler=sampler, optimizer=COBYLA(maxiter=maxiter), reps=p, initial_point=init)
                res = qaoa.compute_minimum_eigenvalue(op)
                stage_evals += res.cost_function_evals
                if best_val is None or res.eigenvalue.real < best_val:
                    best_val, best_pt, best_state = res.eigenvalue.real, res.optimal_point, res.eigenstate
            prev_g, prev_b = best_pt[:p], best_pt[p:]
            history[p] = dict(value=best_val, state=best_state, evals=stage_evals)
        else:
            old_x = np.linspace(0, 1, len(prev_g))
            new_x = np.linspace(0, 1, p)
            g = np.interp(new_x, old_x, prev_g)
            b = np.interp(new_x, old_x, prev_b)
            init = np.concatenate([g, b])
            qaoa = QAOA(sampler=sampler, optimizer=COBYLA(maxiter=maxiter), reps=p, initial_point=init)
            res = qaoa.compute_minimum_eigenvalue(op)
            prev_g, prev_b = res.optimal_point[:p], res.optimal_point[p:]
            history[p] = dict(value=res.eigenvalue.real, state=res.eigenstate, evals=res.cost_function_evals)
    return history


# cut value of every basis state (qubit i = bit i of the integer label)
CUTS = np.array([sum(W[i, j] for i in range(n) for j in range(i + 1, n)
                     if ((s >> i) & 1) != ((s >> j) & 1)) for s in range(2 ** n)])
RANDOM_RATIO = CUTS.mean() / best_cut          # uniform-random partition


def distribution_metrics(state):
    """Metrics of the final QAOA output distribution (dict: basis state -> probability)."""
    probs = np.zeros(2 ** n)
    for s, pr in state.items():
        probs[int(s)] = pr
    probs /= probs.sum()
    return dict(p_opt=probs[CUTS == best_cut].sum(),
                best_sampled=CUTS[probs > 0].max() / best_cut)


N_SEEDS = 20
DEPTHS = [1, 2, 3]
MASTER_SEED = 42

master_rng = np.random.default_rng(MASTER_SEED)
per_seed_seeds = master_rng.integers(0, 2**31 - 1, size=N_SEEDS)

ratios_by_depth = {p: [] for p in DEPTHS}
popt_by_depth = {p: [] for p in DEPTHS}
best_by_depth = {p: [] for p in DEPTHS}
evals_by_depth = {p: [] for p in DEPTHS}

print(f"\nRunning {N_SEEDS} seeded QAOA trials at depths {DEPTHS} (master_seed={MASTER_SEED})...")
for trial_idx, seed in enumerate(per_seed_seeds):
    rng = np.random.default_rng(int(seed))
    sampler = AerSampler(run_options={"shots": 2048, "seed_simulator": int(seed) % (2**31 - 1)})
    history = interp_run(DEPTHS, rng, sampler)
    for p in DEPTHS:
        implied_cut = -(history[p]["value"] + offset)
        ratios_by_depth[p].append(implied_cut / best_cut)
        m = distribution_metrics(history[p]["state"])
        popt_by_depth[p].append(m["p_opt"])
        best_by_depth[p].append(m["best_sampled"])
        evals_by_depth[p].append(history[p]["evals"])
    print(f"  trial {trial_idx+1:2d}/{N_SEEDS} (seed={seed}): "
          + ", ".join(f"p={p}: {ratios_by_depth[p][-1]:.3f}" for p in DEPTHS))

SHOTS = 2048
print(f"\nQAOA results over {N_SEEDS} seeded trials (mean +/- std):")
print(f"  reference: uniform-random partition = {RANDOM_RATIO:.3f} of optimum; "
      f"random sampling hits an optimal partition with prob. {(CUTS == best_cut).mean():.4f} per sample")
for p in DEPTHS:
    r = np.array(ratios_by_depth[p]); po = np.array(popt_by_depth[p])
    bs = np.array(best_by_depth[p]); ev = np.array(evals_by_depth[p])
    gap_closed = (r - RANDOM_RATIO) / (1 - RANDOM_RATIO)
    print(f"  p={p}: expected-cut ratio mean={r.mean():.3f}, std={r.std(ddof=1):.3f}, "
          f"min={r.min():.3f}, max={r.max():.3f}  (n={len(r)})")
    print(f"       share of random-to-optimum gap closed = {gap_closed.mean():.2f} +/- {gap_closed.std(ddof=1):.2f}")
    print(f"       P(sample an optimal partition) = {po.mean():.3f} +/- {po.std(ddof=1):.3f}; "
          f"best sampled value = {bs.mean():.3f} of optimum")
    print(f"       circuit evaluations at this stage = {ev.mean():.0f} +/- {ev.std(ddof=1):.0f} "
          f"(= {ev.mean() * SHOTS:,.0f} shots)")
tot = np.array([sum(evals_by_depth[p][t] for p in DEPTHS) for t in range(N_SEEDS)])
print(f"  total circuit evaluations over all depths = {tot.mean():.0f} +/- {tot.std(ddof=1):.0f} "
      f"(= {tot.mean() * SHOTS:,.0f} shots)")

os.makedirs("results", exist_ok=True)
json.dump(dict(random_ratio=RANDOM_RATIO, shots=SHOTS, n_seeds=N_SEEDS, master_seed=MASTER_SEED,
               ratio={str(p): ratios_by_depth[p] for p in DEPTHS},
               p_opt={str(p): [float(x) for x in popt_by_depth[p]] for p in DEPTHS},
               evals={str(p): [int(x) for x in evals_by_depth[p]] for p in DEPTHS}),
          open("results/qaoa_summary.json", "w"), indent=1)

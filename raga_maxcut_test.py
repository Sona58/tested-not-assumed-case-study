import numpy as np
import itertools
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
    prev_g, prev_b = np.array([]), np.array([])
    history = {}
    for p in depths:
        if p == depths[0]:
            best_val, best_pt = None, None
            for r in range(n_restarts_base):
                init = np.concatenate([rng.uniform(0, np.pi, p), rng.uniform(0, np.pi, p)])
                qaoa = QAOA(sampler=sampler, optimizer=COBYLA(maxiter=maxiter), reps=p, initial_point=init)
                res = qaoa.compute_minimum_eigenvalue(op)
                if best_val is None or res.eigenvalue.real < best_val:
                    best_val, best_pt = res.eigenvalue.real, res.optimal_point
            prev_g, prev_b = best_pt[:p], best_pt[p:]
            history[p] = best_val
        else:
            old_x = np.linspace(0, 1, len(prev_g))
            new_x = np.linspace(0, 1, p)
            g = np.interp(new_x, old_x, prev_g)
            b = np.interp(new_x, old_x, prev_b)
            init = np.concatenate([g, b])
            qaoa = QAOA(sampler=sampler, optimizer=COBYLA(maxiter=maxiter), reps=p, initial_point=init)
            res = qaoa.compute_minimum_eigenvalue(op)
            prev_g, prev_b = res.optimal_point[:p], res.optimal_point[p:]
            history[p] = res.eigenvalue.real
    return history


N_SEEDS = 20
DEPTHS = [1, 2, 3]
MASTER_SEED = 42

master_rng = np.random.default_rng(MASTER_SEED)
per_seed_seeds = master_rng.integers(0, 2**31 - 1, size=N_SEEDS)

ratios_by_depth = {p: [] for p in DEPTHS}

print(f"\nRunning {N_SEEDS} seeded QAOA trials at depths {DEPTHS} (master_seed={MASTER_SEED})...")
for trial_idx, seed in enumerate(per_seed_seeds):
    rng = np.random.default_rng(int(seed))
    sampler = AerSampler(run_options={"shots": 2048, "seed_simulator": int(seed) % (2**31 - 1)})
    history = interp_run(DEPTHS, rng, sampler)
    for p in DEPTHS:
        implied_cut = -(history[p] + offset)
        ratio = implied_cut / best_cut
        ratios_by_depth[p].append(ratio)
    print(f"  trial {trial_idx+1:2d}/{N_SEEDS} (seed={seed}): "
          + ", ".join(f"p={p}: {ratios_by_depth[p][-1]:.3f}" for p in DEPTHS))

print(f"\nQAOA results over {N_SEEDS} seeded trials (ratio to exact optimum, mean +/- std):")
for p in DEPTHS:
    vals = np.array(ratios_by_depth[p])
    print(f"  p={p}: mean={vals.mean():.3f}, std={vals.std(ddof=1):.3f}, "
          f"min={vals.min():.3f}, max={vals.max():.3f}  (n={len(vals)})")

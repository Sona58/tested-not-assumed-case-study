"""Summarise results/maxcut_multi.json: per-instance table, trends with n, and the cost comparison. Writes results/maxcut_multi_summary.csv"""
import json, numpy as np, pandas as pd
from scipy import stats
R = json.load(open("results/maxcut_multi.json")); SH = 2048
rows = []
for r in R:
    q = r["qaoa"]; mm = lambda k, p: float(np.mean(q[str(p)][k]))
    ev = {p: mm("evals", p) for p in (1, 2, 3)}; cum = {1: ev[1], 2: ev[1] + ev[2], 3: ev[1] + ev[2] + ev[3]}
    row = dict(instance=r["instance"], n=r["n"], seeds=r.get("n_seeds", 20), random_ratio=r["random_ratio"], enumeration=r["enumeration_evals"],
               random_search=r["random_search_expected"], sa_hit=r["sa_hit_rate"], p_opt_random=r["p_opt_random"])
    for p in (1, 2, 3):
        gc = [(x - r["random_ratio"]) / (1 - r["random_ratio"]) for x in q[str(p)]["ratio"]]
        row.update({f"ratio_p{p}": mm("ratio", p), f"gap_closed_p{p}": float(np.mean(gc)), f"p_opt_p{p}": mm("p_opt", p),
                    f"enrich_p{p}": mm("p_opt", p) / r["p_opt_random"], f"train_shots_p{p}": cum[p] * SH})
    rows.append(row)
D = pd.DataFrame(rows); D.to_csv("results/maxcut_multi_summary.csv", index=False)
pd.set_option("display.width", 220, "display.float_format", lambda x: f"{x:.3f}")
print(D[["instance", "n", "seeds", "random_ratio", "ratio_p1", "ratio_p2", "ratio_p3", "gap_closed_p1", "gap_closed_p3", "enrich_p1", "enrich_p3", "sa_hit"]].to_string(index=False))
print("\nQAOA expected cut above uniform-random baseline in", int(((D.ratio_p1 > D.random_ratio) & (D.ratio_p2 > D.random_ratio) & (D.ratio_p3 > D.random_ratio)).sum()), "of", len(D), "instances (all three depths)")
print("simulated annealing reached the optimum in every seed on", int((D.sa_hit == 1.0).sum()), "of", len(D), "instances")
for p in (1, 2, 3):
    rho, pv = stats.spearmanr(D.n, D[f"gap_closed_p{p}"]); rho2, pv2 = stats.spearmanr(D.n, D[f"enrich_p{p}"])
    print(f"p={p}: gap closed vs n: Spearman rho={rho:+.2f} (p={pv:.4f}); enrichment of P(opt) vs n: rho={rho2:+.2f} (p={pv2:.3f}); "
          f"gap closed range {D[f'gap_closed_p{p}'].min():.2f}-{D[f'gap_closed_p{p}'].max():.2f}; enrichment {D[f'enrich_p{p}'].min():.1f}x-{D[f'enrich_p{p}'].max():.1f}x")
# depth effect pooled over instances (paired by instance): p3 - p1 and p2 - p1 gap closed
for a, b in ((1, 2), (1, 3)):
    d = D[f"gap_closed_p{b}"] - D[f"gap_closed_p{a}"]; w = stats.wilcoxon(D[f"gap_closed_p{b}"], D[f"gap_closed_p{a}"])
    print(f"depth p={b} minus p={a}, gap closed: mean {d.mean():+.3f} (SE {d.std(ddof=1)/np.sqrt(len(d)):.3f}); instances where deeper is lower: {(d<0).sum()}/{len(d)}; Wilcoxon p={w.pvalue:.4f}")
D["ratio_train_over_enum"] = D.train_shots_p3 / D.enumeration
print("\ncost: QAOA training shots (p<=3) / exact-enumeration evaluations by instance size n:")
print(D.groupby("n").agg(train=("train_shots_p3", "mean"), enum=("enumeration", "mean"), ratio=("ratio_train_over_enum", "mean")).to_string())
print("mean circuit evaluations (all depths) vs n: Spearman", stats.spearmanr(D.n, D.train_shots_p3).statistic.round(2))
print("log2 of mean training shots:", np.log2(D.train_shots_p3.mean()).round(1), "-> enumeration 2^n equals this at n ~", np.log2(D.train_shots_p3.mean()).round(1))

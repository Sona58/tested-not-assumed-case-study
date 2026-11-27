"""
Figures for the manuscript, generated from the actual case-study data/results.
Run after csp_scaling.py and raga_maxcut_test.py (they write results/*.json).
  fig_instances.png : (a) allowed bol transitions, (b) consonance graph with Euler weights
  fig_results.png   : (a) Case Study I cost vs sequence length, (b) Case Study II solution quality
"""
import json, itertools
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
from corpus import build_transition_matrix
from raga_consonance import build_consonance_graph, RAGA_YAMAN

# ---------------- instances ----------------
vocab = ['Dha', 'Dhin', 'Na', 'Tin', '-']
T, _, _ = build_transition_matrix(vocab)
G = nx.DiGraph(); G.add_nodes_from(vocab)
for a in vocab:
    for b in vocab:
        if a != b and T[vocab.index(a), vocab.index(b)] <= 0:
            G.add_edge(a, b)

W = build_consonance_graph(RAGA_YAMAN); n = len(RAGA_YAMAN)
cuts = {b: sum(W[i, j] for i in range(n) for j in range(i + 1, n) if b[i] != b[j])
        for b in itertools.product([0, 1], repeat=n)}
best = max(cuts, key=cuts.get)

fig, ax = plt.subplots(1, 2, figsize=(10, 4.6))
pos = nx.circular_layout(G)
nx.draw_networkx_nodes(G, pos, node_size=1500, node_color="#f4d9a0", edgecolors="#8a5a1c", ax=ax[0])
nx.draw_networkx_labels(G, pos, font_size=10, font_weight="bold", ax=ax[0])
nx.draw_networkx_edges(G, pos, arrowstyle="-|>", arrowsize=14, edge_color="#8a5a1c",
                       connectionstyle="arc3,rad=0.15", node_size=1500, ax=ax[0])
ax[0].set_title(f"(a) Case Study I: allowed bol transitions\n({G.number_of_edges()} of 20 possible; "
                f"sequences must also end on Dha)", fontsize=9)
ax[0].set_axis_off()

H = nx.Graph()
for i in range(n):
    H.add_node(RAGA_YAMAN[i])
for i, j in itertools.combinations(range(n), 2):
    H.add_edge(RAGA_YAMAN[i], RAGA_YAMAN[j], w=W[i, j])
pos2 = nx.circular_layout(H)
cols = ["#cfe8cf" if best[i] == 0 else "#f6c9c9" for i in range(n)]
ws = np.array([H[u][v]['w'] for u, v in H.edges()])
nx.draw_networkx_edges(H, pos2, width=0.3 + 3.2 * ws / ws.max(), edge_color="#7a7a7a", alpha=0.55, ax=ax[1])
nx.draw_networkx_nodes(H, pos2, node_size=1100, node_color=cols, edgecolors="#333333", ax=ax[1])
nx.draw_networkx_labels(H, pos2, font_size=9, font_weight="bold", ax=ax[1])
ax[1].set_title(f"(b) Case Study II: Raga Yaman consonance graph\n(edge width = Euler gradus weight; "
                f"colours = optimal partition, cut = {cuts[best]:.0f})", fontsize=9)
ax[1].set_axis_off()
plt.tight_layout(); plt.savefig("fig_instances.png", dpi=220, bbox_inches="tight"); plt.close()

# ---------------- results ----------------
csp = json.load(open("results/csp_scaling.json"))
q = json.load(open("results/qaoa_summary.json"))
d = [r["d"] for r in csp]
fig, ax = plt.subplots(1, 2, figsize=(10, 4))
ax[0].plot(d, [r["random"] for r in csp], "s--", color="#999999", label="Random sampling (N/K)")
ax[0].plot(d, [r["grover_raw"] for r in csp], "o-", color="#4c78a8", label="Grover, raw oracle calls")
ax[0].plot(d, [r["grover_norm"] for r in csp], "o-", color="#1f4e79", label="Grover, cost-normalized (calls × d)")
ax[0].errorbar(d, [r["bt_mean"] for r in csp], yerr=[r["bt_sd"] for r in csp], fmt="^-", color="#e45756",
               capsize=3, label="Backtracking, mean ± SD (50 orderings)")
ax[0].set_xlabel("Sequence length d"); ax[0].set_ylabel("Cost (elementary operations)")
ax[0].set_title("(a) Case Study I: cost vs. sequence length", fontsize=9)
ax[0].legend(fontsize=7); ax[0].grid(alpha=0.3)

labels = ["Uniform\nrandom", "QAOA\np=1", "QAOA\np=2", "QAOA\np=3", "Simulated annealing\n(best of 8 restarts)"]
means = [q["random_ratio"]] + [np.mean(q["ratio"][str(p)]) for p in (1, 2, 3)] + [1.0]
sds = [0] + [np.std(q["ratio"][str(p)], ddof=1) for p in (1, 2, 3)] + [0]
ax[1].bar(labels, [100 * m for m in means], yerr=[100 * s for s in sds], capsize=3,
          color=["#bbbbbb", "#4c78a8", "#4c78a8", "#4c78a8", "#e45756"], edgecolor="black", linewidth=0.5)
for i, (m, s) in enumerate(zip(means, sds)):
    ax[1].text(i, 100 * m + 100 * s + 1.5, f"{100*m:.1f}" + (f"±{100*s:.1f}" if s else ""), ha="center", fontsize=7.5)
ax[1].set_ylim(0, 115); ax[1].set_ylabel("Expected cut, % of exact optimum")
ax[1].set_title("(b) Case Study II: solution quality (expected cut)", fontsize=9)
ax[1].tick_params(axis="x", labelsize=8)
plt.tight_layout(); plt.savefig("fig_results.png", dpi=220, bbox_inches="tight"); plt.close()
print("saved fig_instances.png, fig_results.png")

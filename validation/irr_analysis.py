"""
Inter-rater reliability analysis for the claim-taxonomy validation study.

Input : CSV with one row per (paper, rater):
        paper_id, rater, primary_category, comparative_language, comparative_evidence
        (see CODEBOOK.md; missing codes may be left empty)
Output: agreement statistics with bootstrap 95% CIs, printed and saved to irr_report.txt

Statistics
  * Krippendorff's alpha (any number of raters, missing data allowed)
      - primary_category      : nominal
      - comparative_language  : ordinal (0-2)
      - comparative_evidence  : ordinal (0-3)
  * mean pairwise Cohen's kappa (nominal; linear-weighted for the ordinal variables)
  * mean pairwise percent agreement
  * derived binary 'slippage' flag (comparative_language >= 1 AND comparative_evidence <= 1):
    Krippendorff's alpha / mean pairwise Cohen's kappa
  * confusion matrix of primary_category (pooled over rater pairs)

Usage:  python irr_analysis.py ratings.csv
"""
import sys, itertools
import numpy as np
import pandas as pd


# ---------------------------------------------------------------- Krippendorff
def _delta2(values, counts, metric):
    k = len(values)
    D = np.zeros((k, k))
    cum = np.cumsum(counts)
    for a in range(k):
        for b in range(k):
            if a == b:
                continue
            if metric == "nominal":
                D[a, b] = 1.0
            elif metric == "interval":
                D[a, b] = (values[a] - values[b]) ** 2
            elif metric == "ordinal":
                lo, hi = min(a, b), max(a, b)
                s = counts[lo:hi + 1].sum() - (counts[lo] + counts[hi]) / 2.0
                D[a, b] = s ** 2
    return D


def krippendorff_alpha(data, metric="nominal"):
    """data: 2-D array, rows = raters, columns = units, np.nan = missing."""
    data = np.asarray(data, dtype=float)
    vals = np.unique(data[~np.isnan(data)])
    if len(vals) < 2:
        return np.nan
    idx = {v: i for i, v in enumerate(vals)}
    k = len(vals)
    o = np.zeros((k, k))                            # coincidence matrix
    for u in range(data.shape[1]):
        col = data[:, u]; col = col[~np.isnan(col)]
        m = len(col)
        if m < 2:
            continue
        for i, j in itertools.permutations(range(m), 2):
            o[idx[col[i]], idx[col[j]]] += 1.0 / (m - 1)
    n_c = o.sum(axis=1); n = n_c.sum()
    D = _delta2(vals, n_c, metric)
    Do = (o * D).sum() / n
    De = (np.outer(n_c, n_c) * D).sum() / (n * (n - 1))
    return 1.0 - Do / De if De > 0 else np.nan


# ---------------------------------------------------------------- Cohen's kappa
def cohen_kappa(a, b, weights=None):
    a = np.asarray(a); b = np.asarray(b)
    ok = ~(pd.isna(a) | pd.isna(b)); a, b = a[ok], b[ok]
    if len(a) == 0:
        return np.nan
    cats = np.unique(np.concatenate([a, b])); k = len(cats)
    if k < 2:
        return np.nan
    ix = {c: i for i, c in enumerate(cats)}
    O = np.zeros((k, k))
    for x, y in zip(a, b):
        O[ix[x], ix[y]] += 1
    O /= O.sum()
    E = np.outer(O.sum(1), O.sum(0))
    if weights == "linear":
        Wt = np.abs(np.subtract.outer(np.arange(k), np.arange(k))) / (k - 1)
    else:
        Wt = 1.0 - np.eye(k)
    den = (Wt * E).sum()
    return 1.0 - (Wt * O).sum() / den if den > 0 else np.nan


def mean_pairwise(wide, fn):
    raters = list(wide.columns.levels[1]) if hasattr(wide.columns, "levels") else list(wide.columns)
    return raters


# ---------------------------------------------------------------- pipeline
VARS = {"primary_category": ("nominal", None),
        "comparative_language": ("ordinal", "linear"),
        "comparative_evidence": ("ordinal", "linear")}


def load(path):
    df = pd.read_csv(path)
    df["slippage"] = np.where(df[["comparative_language", "comparative_evidence"]].isna().any(axis=1), np.nan,
                              ((df.comparative_language >= 1) & (df.comparative_evidence <= 1)).astype(float))
    return df


def matrix(df, var):
    w = df.pivot(index="rater", columns="paper_id", values=var)
    return w


def pair_stats(w, weights):
    ks, pa = [], []
    for r1, r2 in itertools.combinations(w.index, 2):
        a, b = w.loc[r1].values, w.loc[r2].values
        ok = ~(pd.isna(a) | pd.isna(b))
        if ok.sum() == 0:
            continue
        ks.append(cohen_kappa(a, b, weights)); pa.append(np.mean(a[ok] == b[ok]))
    return np.nanmean(ks), np.mean(pa)


def boot_ci(df, var, metric, n_boot=2000, seed=1):
    rng = np.random.default_rng(seed)
    w = matrix(df, var); papers = w.columns.values
    est = krippendorff_alpha(w.values, metric)
    bs = []
    for _ in range(n_boot):
        pick = rng.choice(len(papers), size=len(papers), replace=True)
        a = krippendorff_alpha(w.values[:, pick], metric)
        if not np.isnan(a):
            bs.append(a)
    lo, hi = np.percentile(bs, [2.5, 97.5]) if bs else (np.nan, np.nan)
    return est, lo, hi


def report(path):
    df = load(path)
    lines = []
    P = lambda s="": (print(s), lines.append(s))
    P(f"Ratings file: {path}")
    P(f"Papers: {df.paper_id.nunique()} | Raters: {df.rater.nunique()} ({', '.join(sorted(df.rater.unique()))})")
    P()
    P(f"{'variable':<22}{'metric':<9}{'Krippendorff alpha [95% CI]':<32}{'mean Cohen kappa':>17}{'mean % agree':>14}")
    for var, (metric, wt) in VARS.items():
        a, lo, hi = boot_ci(df, var, metric)
        k, pa = pair_stats(matrix(df, var), wt)
        P(f"{var:<22}{metric:<9}{a:6.3f} [{lo:5.3f}, {hi:5.3f}]{'':<10}{k:17.3f}{100*pa:13.1f}%")
    a, lo, hi = boot_ci(df.dropna(subset=["slippage"]), "slippage", "nominal")
    k, pa = pair_stats(matrix(df, "slippage"), None)
    P(f"{'slippage (derived)':<22}{'nominal':<9}{a:6.3f} [{lo:5.3f}, {hi:5.3f}]{'':<10}{k:17.3f}{100*pa:13.1f}%")
    P()
    P("Interpretation guide (Krippendorff): alpha >= 0.800 reliable; 0.667-0.800 tentative; < 0.667 unreliable.")
    P()
    P("Pooled confusion matrix of primary_category over all rater pairs (rows = rater 1, cols = rater 2):")
    w = matrix(df, "primary_category"); cats = [1, 2, 3, 4, 5]
    C = pd.DataFrame(0, index=cats, columns=cats)
    for r1, r2 in itertools.combinations(w.index, 2):
        for x, y in zip(w.loc[r1], w.loc[r2]):
            if pd.notna(x) and pd.notna(y):
                C.loc[int(x), int(y)] += 1; 
                if x != y: C.loc[int(y), int(x)] += 1
    P(C.to_string())
    open("irr_report.txt", "w").write("\n".join(lines))


if __name__ == "__main__":
    report(sys.argv[1])

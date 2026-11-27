"""Significance tests that respect the dependence between the series of a hierarchy.

The paired tests of `significance` treat the series as independent units (Wilcoxon over
series, series-and-origins bootstrap, Friedman / Nemenyi / MCB over series). In a hierarchy they
are not: an aggregate is the sum of its children, and series that share a parent (a State, a
store) or a cross-cutting attribute (a travel purpose, a department) share shocks. Treating 555
or 2 114 correlated series as independent overstates the information and makes p-values too small.

The tests here resample whole groups of series instead of single series.

Clustering of the series (`series_factors`): every series gets two labels,

- a geographic subtree ``geo``: Tourism, the State (A to G) the series belongs to, or "Total"
  for the national series; M5, the store (CA_1 ... WI_3), or "<state>*" for the state-level
  series, or "Total";
- a product / purpose label ``prod``: Tourism, the travel purpose (Hol, Vis, Bus, Oth, or
  "All" for the purely geographic series); M5, the department (FOODS_1 ... ), or
  "<category>*" for the category-level series, or "All".

Bootstrap schemes (`cluster_bootstrap`), each also resampling the forecast origins (a whole
test window is one block), as `significance.bootstrap_ratio` does:

- ``iid``: series resampled one by one (the existing test, for reference);
- ``subtree``: geographic subtrees resampled whole (one-way cluster bootstrap): a State with
  all its zones, regions and purposes is drawn or not drawn;
- ``crossed``: subtrees and purposes / departments resampled independently, and a series
  enters with the product of the multiplicities of its two labels (the "pigeonhole" bootstrap
  of Owen, 2007, for crossed random effects). It allows shocks shared along both dimensions of
  a grouped hierarchy. It is the most conservative of the three.

The statistic is the ratio of the (weighted) mean metric of method A to that of method B over
the replicate, i.e. the same ratio as the reported relative difference. For WRMSSE the per-series
values are weighted contributions w * RMSSE, so the ratio of sums is the ratio of WRMSSE.

Note: the Diebold-Mariano tests over origins (`dm_test`, `dm_blocks_test`) already average the
loss differential over all the series of a level for each target period, so the dependence
between series is inside each time point: they need no correction. Only the tests whose units
are series do.

MCB on the bottom level only (`significance.nemenyi_mcb` applied to the bottom series, which
are not sums of one another) and MCB with forecast origins as units are in
scripts/dependence_tests.py.
"""

from __future__ import annotations

import re

import numpy as np
import pandas as pd

from .significance import holm

TOURISM_PURPOSES = ("All", "Hol", "Vis", "Bus", "Oth")


def tourism_factors(ids) -> pd.DataFrame:
    """geo = State letter or 'Total', prod = purpose, for TourismLarge ids ('AABHol')."""
    rows = []
    for u in ids:
        geo, purpose = u[:-3], u[-3:]
        if purpose not in TOURISM_PURPOSES:
            raise ValueError(f"unexpected Tourism id {u!r}")
        rows.append({"id": u, "geo": "Total" if geo == "Total" else geo[0], "prod": purpose})
    return pd.DataFrame(rows).set_index("id")


_STORE = re.compile(r"^[A-Z]{2}_\d$")
_STATE = re.compile(r"^[A-Z]{2}$")


def m5_factors(ids) -> pd.DataFrame:
    """geo = store (or '<state>*', 'Total'), prod = department (or '<category>*', 'All')."""
    rows = []
    for u in ids:
        if "/" in u:
            g, p = u.split("/", 1)
        elif u == "Total":
            g, p = "Total", "All"
        elif _STORE.match(u) or _STATE.match(u):
            g, p = u, "All"
        else:
            g, p = "Total", u
        geo = g if _STORE.match(g) else ("Total" if g == "Total" else g + "*")
        parts = p.split("_")
        if p == "All":
            prod = "All"
        elif len(parts) == 1:  # category
            prod = p + "*"
        else:  # department or item
            prod = "_".join(parts[:2])
        rows.append({"id": u, "geo": geo, "prod": prod})
    return pd.DataFrame(rows).set_index("id")


def series_factors(dataset: str, ids) -> pd.DataFrame:
    if dataset.startswith("Tourism"):
        return tourism_factors(ids)
    if dataset == "M5":
        return m5_factors(ids)
    raise ValueError(f"no clustering defined for {dataset}")


def _codes(labels) -> tuple[np.ndarray, int]:
    codes, uniq = pd.factorize(pd.Series(list(labels)))
    return codes.astype(int), len(uniq)


def cluster_bootstrap(
    A: np.ndarray,
    B: np.ndarray,
    factors: pd.DataFrame | None,
    scheme: str,
    n_boot: int = 5000,
    seed: int = 0,
) -> dict:
    """Bootstrap of sum(A) / sum(B) for (O, n) per-(origin, series) values.

    `factors` (n rows, columns geo / prod, in the order of the series) defines the clusters;
    `scheme` is 'iid', 'subtree' or 'crossed' (see the module docstring). Origins are always
    resampled with replacement. Series with a non-finite value in A or B are dropped.
    Returns the observed ratio, a 95 % percentile interval, the two-sided p-value of
    ratio = 1 and the number of clusters.
    """
    ok = np.isfinite(A).all(axis=0) & np.isfinite(B).all(axis=0)
    A, B = A[:, ok], B[:, ok]
    O, n = A.shape
    rng = np.random.default_rng(seed)
    ratio = A.sum() / B.sum()
    mo = rng.multinomial(O, np.full(O, 1 / O), size=n_boot).astype(float)  # (n_boot, O)

    if scheme == "iid":
        g, G = np.arange(n), n
        h, H = np.zeros(n, dtype=int), 1
    elif scheme == "subtree":
        g, G = _codes(factors["geo"].to_numpy()[ok])
        h, H = np.zeros(n, dtype=int), 1
    elif scheme == "crossed":
        g, G = _codes(factors["geo"].to_numpy()[ok])
        h, H = _codes(factors["prod"].to_numpy()[ok])
    else:
        raise ValueError(scheme)

    # Cell totals per origin: SA[o, g, h] = sum of A over the series of cell (g, h).
    SA = np.zeros((O, G, H))
    SB = np.zeros((O, G, H))
    np.add.at(SA, (slice(None), g, h), A)
    np.add.at(SB, (slice(None), g, h), B)

    reps = np.empty(n_boot)
    chunk = 500
    for s in range(0, n_boot, chunk):
        k = min(chunk, n_boot - s)
        mg = rng.multinomial(G, np.full(G, 1 / G), size=k).astype(float)  # (k, G)
        mh = (
            rng.multinomial(H, np.full(H, 1 / H), size=k).astype(float)
            if H > 1
            else np.ones((k, 1))
        )
        num = np.einsum("ko,ogh,kg,kh->k", mo[s : s + k], SA, mg, mh)
        den = np.einsum("ko,ogh,kg,kh->k", mo[s : s + k], SB, mg, mh)
        reps[s : s + k] = num / den
    reps = reps[np.isfinite(reps)]
    lo, hi = np.quantile(reps, [0.025, 0.975])
    p = min(1.0, 2 * min(np.mean(reps >= 1), np.mean(reps <= 1)))
    return {
        "ratio": float(ratio),
        "lo": float(lo),
        "hi": float(hi),
        "p": float(p),
        "n_clusters": int(G if H == 1 else G * H),
        "n_geo": int(G),
        "n_prod": int(H),
    }


def compare(
    pairs,
    values: dict,
    levels: dict,
    factors: pd.DataFrame,
    schemes=("iid", "subtree", "crossed"),
    n_boot: int = 5000,
    seed: int = 0,
) -> pd.DataFrame:
    """Rows: pair x metric x level x scheme. values[(key, metric)] is the (O, n) array of
    per-series values whose sum over a level is proportional to the level metric."""
    rows = []
    for a, b in pairs:
        for metric in sorted({m for (_, m) in values}):
            if (a, metric) not in values or (b, metric) not in values:
                continue
            VA, VB = values[(a, metric)], values[(b, metric)]
            for level, idx in levels.items():
                for scheme in schemes:
                    r = cluster_bootstrap(
                        VA[:, idx], VB[:, idx], factors.iloc[idx], scheme, n_boot, seed
                    )
                    rows.append(
                        {
                            "a": "/".join(a),
                            "b": "/".join(b),
                            "metric": metric,
                            "level": level,
                            "scheme": scheme,
                            "n_series": len(idx),
                            "rel_diff": r["ratio"] - 1,
                            "lo": r["lo"] - 1,
                            "hi": r["hi"] - 1,
                            "p": r["p"],
                            "n_geo": r["n_geo"],
                            "n_prod": r["n_prod"],
                        }
                    )
    df = pd.DataFrame(rows)
    df["p_holm"] = np.nan
    for _, g in df.groupby(["metric", "scheme"]):
        df.loc[g.index, "p_holm"] = holm(g["p"].to_numpy())
    return df

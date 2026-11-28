"""Paired significance tests between forecasting methods on a hierarchy.

Every method is evaluated on exactly the same targets (same series, origins and horizons), so
two methods can be compared on their *loss differences* target by target: a paired design.

Losses are scaled like MASE / RMSSE, with the scale of each series computed on the training
panel of each origin:

    a[o, i, t] = |y - yhat| / mean|y_t - y_{t-m}|          (absolute scaled error, MASE)
    q[o, i, t] = (y - yhat)^2 / mean (y_t - y_{t-m})^2     (squared scaled error, RMSSE^2)

Arrays have shape (n_origins, n_series, horizon). The level metric reported elsewhere is
mean_{o, i} mean_t a  (MASE) and mean_{o, i} sqrt(mean_t q)  (RMSSE).

Tests (see docs/results/tourism_large/README.md, section 6, for the derivations):

- `dm_test`: Diebold-Mariano on the loss differential averaged over the series of a level,
  indexed by target month (n_origins * horizon points), with a Bartlett HAC variance and the
  Harvey-Leybourne-Newbold small-sample correction.
- `dm_blocks_test`: the same differential, with one block per origin (batch means, t(O - 1)).
  With 4 origins the HAC version over-rejects (about 16 % instead of 5 % in simulation);
  this one keeps its size.
- `wilcoxon_test`: Wilcoxon signed-rank on per-series metrics (averaged over origins).
- `bootstrap_ratio`: two-way bootstrap (series and origins resampled with replacement) of the
  ratio metric(A) / metric(B), percentile interval and p-value.
- `holm`: Holm step-down adjustment of a family of p-values.
- `nemenyi_mcb`: Friedman test, mean ranks, Nemenyi critical difference and MCB
  ("multiple comparisons with the best") over several methods.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from . import data
from .experiment import (
    cache_name,
    level_weights,
    load_base,
    load_dataset,
    metric_scales,
    origins,
    prepare_base,
    reconcile,
    td_chain,
    to_panel,
)


def load_losses(cfg: dict, data_dir: str = "data", out_dir: str = "results", methods=None):
    """Scaled losses of every (model, method) of a config, from the forecast cache.

    Returns (losses, ids, tags) where losses[(model, method)] = (a, q), each (O, n, h).
    The cache must have been filled by `experiment.run` (scripts/run_experiment.py).
    """
    Y_df, S_df, tags = load_dataset(cfg, data_dir)
    ids = list(S_df.index)
    S = S_df.to_numpy(dtype=float)
    Y, _ = to_panel(Y_df, ids)
    h = cfg["horizon"]
    engine = cfg.get("reconciler", "dense")
    cutoffs = origins(Y.shape[1], h, cfg.get("n_origins", 1), cfg.get("origin_step"))
    cache = Path(out_dir) / data.label(cfg) / "cache"
    methods = methods or cfg["reconciliation"]
    chain = td_chain(S, ids, tags, cfg.get("td_levels"))

    scales = [metric_scales(Y[:, :c], cfg) for c in cutoffs]
    losses = {}
    for model in cfg["models"]:
        bases = []
        for c in cutoffs:
            f = cache / cache_name(cfg, model, c)
            if not f.exists():
                raise FileNotFoundError(f"{f} missing: run scripts/run_experiment.py first")
            base, used, _ = load_base(f)
            bases.append(prepare_base(base, used, cfg, model))
        for method in methods:
            a = np.empty((len(cutoffs), len(ids), h))
            q = np.empty_like(a)
            for k, (c, base) in enumerate(zip(cutoffs, bases)):
                err = Y[:, c : c + h] - reconcile(method, S, base, Y[:, :c], chain, engine)
                s1, s2 = scales[k]
                a[k] = np.abs(err) / s1[:, None]
                q[k] = err**2 / s2[:, None]
            losses[(model, method)] = (a, q)
    return losses, ids, tags


def load_weights(cfg: dict, data_dir: str = "data") -> np.ndarray | None:
    """WRMSSE weights (O, n) of a config with ``wrmsse: true`` (see `experiment.level_weights`),
    one row per origin in the order of `load_losses`; None otherwise."""
    if not cfg.get("wrmsse"):
        return None
    from .m5 import dollar_sales

    Y_df, S_df, tags = load_dataset(cfg, data_dir)
    ids = list(S_df.index)
    T = Y_df["ds"].nunique()
    cutoffs = origins(T, cfg["horizon"], cfg.get("n_origins", 1), cfg.get("origin_step"))
    dollars = dollar_sales(data_dir, **cfg.get("dataset_kwargs", {}))
    return np.stack([level_weights(dollars, c, ids, tags) for c in cutoffs])


def series_metric(a: np.ndarray, q: np.ndarray, metric: str) -> np.ndarray:
    """Per-(origin, series) metric, shape (O, n)."""
    if metric == "mase":
        return a.mean(axis=2)
    if metric == "rmsse":
        return np.sqrt(q.mean(axis=2))
    raise ValueError(metric)


# --------------------------------------------------------------------------- pairwise tests


def dm_test(d: np.ndarray, h: int, lag: int | None = None) -> dict:
    """Diebold-Mariano test of E[d] = 0 for a loss-differential series d (length T).

    Long-run variance by Newey-West (Bartlett weights, `lag` = h - 1 by default), statistic
    multiplied by the Harvey-Leybourne-Newbold factor and compared with Student t(T - 1).
    """
    d = np.asarray(d, dtype=float)
    T = d.size
    lag = h - 1 if lag is None else lag
    dbar = d.mean()
    u = d - dbar
    lrv = u @ u / T
    for k in range(1, lag + 1):
        lrv += 2 * (1 - k / (lag + 1)) * (u[k:] @ u[:-k]) / T
    if lrv <= 0:
        return {"dm_stat": np.nan, "dm_p": np.nan}
    stat = dbar / np.sqrt(lrv / T)
    hln = np.sqrt((T + 1 - 2 * h + h * (h - 1) / T) / T)
    stat *= hln
    p = 2 * stats.t.sf(abs(stat), df=T - 1)
    return {"dm_stat": float(stat), "dm_p": float(p)}


def dm_blocks_test(d: np.ndarray, n_blocks: int) -> dict:
    """Diebold-Mariano with a batch-means variance: d is cut into `n_blocks` consecutive
    blocks (here one block per forecast origin), the statistic is the t-statistic of the block
    means, compared with Student t(n_blocks - 1). Valid with very few, internally correlated
    blocks (fixed-b reasoning), at the cost of power.
    """
    m = np.asarray(d, dtype=float).reshape(n_blocks, -1).mean(axis=1)
    sd = m.std(ddof=1)
    if n_blocks < 2 or sd == 0:
        return {"dmb_stat": np.nan, "dmb_p": np.nan}
    stat = m.mean() / (sd / np.sqrt(n_blocks))
    return {"dmb_stat": float(stat), "dmb_p": float(2 * stats.t.sf(abs(stat), n_blocks - 1))}


def wilcoxon_test(xa: np.ndarray, xb: np.ndarray) -> dict:
    """Wilcoxon signed-rank test on paired per-series metrics (NaN pairs dropped)."""
    d = xa - xb
    d = d[np.isfinite(d)]
    out = {"n_units": int(d.size), "share_a_better": float(np.mean(d < 0)) if d.size else np.nan}
    if d.size < 6 or np.all(d == 0):
        return {**out, "wilcoxon_stat": np.nan, "wilcoxon_p": np.nan}
    res = stats.wilcoxon(d, zero_method="wilcox", alternative="two-sided")
    return {**out, "wilcoxon_stat": float(res.statistic), "wilcoxon_p": float(res.pvalue)}


def bootstrap_ratio(ma: np.ndarray, mb: np.ndarray, n_boot: int = 2000, seed: int = 0) -> dict:
    """Two-way bootstrap of mean(ma) / mean(mb) for (O, n) per-(origin, series) metrics.

    Each replicate draws n series and O origins with replacement (an origin is a block of
    `horizon` consecutive months, kept whole), and recomputes the ratio of means.
    """
    rng = np.random.default_rng(seed)
    O, n = ma.shape
    ok = np.isfinite(ma).all(axis=0) & np.isfinite(mb).all(axis=0)
    ma, mb = ma[:, ok], mb[:, ok]
    n = ma.shape[1]
    ratio = ma.mean() / mb.mean()
    if n < 2:
        return {"ratio": float(ratio), "boot_lo": np.nan, "boot_hi": np.nan, "boot_p": np.nan}
    reps = np.empty(n_boot)
    for b in range(n_boot):
        oi = rng.integers(0, O, O)
        si = rng.integers(0, n, n)
        reps[b] = ma[np.ix_(oi, si)].mean() / mb[np.ix_(oi, si)].mean()
    lo, hi = np.quantile(reps, [0.025, 0.975])
    p = min(1.0, 2 * min(np.mean(reps >= 1), np.mean(reps <= 1)))
    return {"ratio": float(ratio), "boot_lo": float(lo), "boot_hi": float(hi), "boot_p": float(p)}


def holm(p: np.ndarray) -> np.ndarray:
    """Holm step-down adjusted p-values (NaN kept as NaN, ignored in the family)."""
    p = np.asarray(p, dtype=float)
    out = np.full_like(p, np.nan)
    idx = np.where(np.isfinite(p))[0]
    m = idx.size
    if m == 0:
        return out
    order = idx[np.argsort(p[idx])]
    adj = np.minimum(1.0, (m - np.arange(m)) * p[order])
    out[order] = np.maximum.accumulate(adj)
    return out


def _wrmsse_rows(a_key, b_key, ra, rb, weights, levels, n_levels, n_boot, seed) -> list[dict]:
    """WRMSSE comparison rows: per level the dollar-weighted RMSSE, "Overall" the mean of the
    levels (the M5 score). Units are weighted per-series contributions c = w * RMSSE (summed
    within a level, divided by the number of levels for "Overall"), so the ratio of means is
    the ratio of WRMSSE. Over time only the block test applies (one value per origin)."""
    rows = []
    ca_all = weights * np.nan_to_num(ra)
    cb_all = weights * np.nan_to_num(rb)
    for level, idx in levels.items():
        div = n_levels if level == "Overall" else 1.0
        ca, cb = ca_all[:, idx] / div, cb_all[:, idx] / div
        row = {
            "a": "/".join(a_key),
            "b": "/".join(b_key),
            "metric": "wrmsse",
            "level": level,
            "n_series": len(idx),
            "metric_a": float(ca.sum(axis=1).mean()),
            "metric_b": float(cb.sum(axis=1).mean()),
        }
        row["rel_diff"] = row["metric_a"] / row["metric_b"] - 1
        row.update({"dm_stat": np.nan, "dm_p": np.nan})
        row.update(dm_blocks_test((ca - cb).sum(axis=1), ca.shape[0]))
        row.update(wilcoxon_test(ca.mean(axis=0), cb.mean(axis=0)))
        row.update(bootstrap_ratio(ca, cb, n_boot, seed))
        rows.append(row)
    return rows


def pairwise(
    losses: dict,
    pairs,
    ids,
    tags,
    h: int,
    n_boot: int = 2000,
    seed: int = 0,
    weights: np.ndarray | None = None,
) -> pd.DataFrame:
    """All pairwise tests, for each pair, metric and level (plus 'Overall').

    With `weights` (O, n) from `load_weights`, the WRMSSE is compared too (metric "wrmsse").
    """
    pos = {u: k for k, u in enumerate(ids)}
    levels = {
        **{lv: [pos[u] for u in m] for lv, m in tags.items()},
        "Overall": list(range(len(ids))),
    }
    rows = []
    for a_key, b_key in pairs:
        (aa, qa), (ab, qb) = losses[a_key], losses[b_key]
        for metric in ("mase", "rmsse"):
            ma, mb = series_metric(aa, qa, metric), series_metric(ab, qb, metric)
            # DM loss: absolute scaled error for MASE, squared scaled error for RMSSE.
            la, lb = (aa, ab) if metric == "mase" else (qa, qb)
            for level, idx in levels.items():
                d_t = np.nanmean(la[:, idx, :] - lb[:, idx, :], axis=1).ravel()
                row = {
                    "a": "/".join(a_key),
                    "b": "/".join(b_key),
                    "metric": metric,
                    "level": level,
                    "n_series": len(idx),
                    "metric_a": float(np.nanmean(ma[:, idx])),
                    "metric_b": float(np.nanmean(mb[:, idx])),
                }
                row["rel_diff"] = row["metric_a"] / row["metric_b"] - 1
                row.update(dm_test(d_t, h))
                row.update(dm_blocks_test(d_t, la.shape[0]))
                row.update(
                    wilcoxon_test(np.nanmean(ma[:, idx], axis=0), np.nanmean(mb[:, idx], axis=0))
                )
                row.update(bootstrap_ratio(ma[:, idx], mb[:, idx], n_boot, seed))
                rows.append(row)
        if weights is not None:
            ra, rb = series_metric(aa, qa, "rmsse"), series_metric(ab, qb, "rmsse")
            rows += _wrmsse_rows(a_key, b_key, ra, rb, weights, levels, len(tags), n_boot, seed)
    df = pd.DataFrame(rows)
    # Holm within each family: one test type x one metric, over all pairs and levels.
    for test in ("dm", "dmb", "wilcoxon", "boot"):
        df[f"{test}_p_holm"] = np.nan
        for metric, g in df.groupby("metric"):
            df.loc[g.index, f"{test}_p_holm"] = holm(g[f"{test}_p"].to_numpy())
    return df


# --------------------------------------------------------------------------- multiple models


def nemenyi_mcb(X: np.ndarray, names, alpha: float = 0.05) -> tuple[pd.DataFrame, dict]:
    """Friedman test, mean ranks, Nemenyi critical difference and MCB.

    X: (N units, k methods) of losses (lower is better). Rank 1 = best on that unit.
    Two methods differ (Nemenyi) when their mean ranks differ by more than
    CD = q_{alpha, k, inf} / sqrt(2) * sqrt(k (k + 1) / (6 N)).
    MCB: a method is "as good as the best" when its interval mean_rank +/- CD / 2 overlaps
    the interval of the best method.
    """
    X = X[np.isfinite(X).all(axis=1)]
    N, k = X.shape
    R = stats.rankdata(X, axis=1)
    mean_rank = R.mean(axis=0)
    chi2, p_fried = stats.friedmanchisquare(*X.T)
    q = stats.studentized_range.ppf(1 - alpha, k, np.inf)
    cd = q / np.sqrt(2) * np.sqrt(k * (k + 1) / (6 * N))
    best = mean_rank.min()
    df = pd.DataFrame(
        {
            "method": list(names),
            "mean_rank": mean_rank,
            "mcb_lo": mean_rank - cd / 2,
            "mcb_hi": mean_rank + cd / 2,
        }
    )
    df["as_good_as_best"] = df["mcb_lo"] <= best + cd / 2
    df = df.sort_values("mean_rank").reset_index(drop=True)
    info = {"N": N, "k": k, "friedman_chi2": float(chi2), "friedman_p": float(p_fried), "cd": cd}
    return df, info


def ranking(losses: dict, keys, ids, tags, metric: str, alpha: float = 0.05):
    """Nemenyi / MCB per level, units = series (metric averaged over origins)."""
    pos = {u: k for k, u in enumerate(ids)}
    levels = {
        **{lv: [pos[u] for u in m] for lv, m in tags.items()},
        "Overall": list(range(len(ids))),
    }
    M = np.stack([np.nanmean(series_metric(*losses[key], metric), axis=0) for key in keys], axis=1)
    names = ["/".join(key) for key in keys]
    tables, infos = [], []
    for level, idx in levels.items():
        if len(idx) < 10:
            continue
        t, info = nemenyi_mcb(M[idx], names, alpha)
        t.insert(0, "level", level)
        t.insert(0, "metric", metric)
        tables.append(t)
        infos.append({"metric": metric, "level": level, **info})
    return pd.concat(tables, ignore_index=True), pd.DataFrame(infos)

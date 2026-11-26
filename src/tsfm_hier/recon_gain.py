"""Gain of reconciliation, model by model, and paired tests on the gain itself.

The question is not "is model A better than ETS?" but "how much does reconciliation add on top
of each model?", with ETS as the classical reference. For a model m and a method r (BU, TD,
OLS, WLS, MinT) the gain is

    G(m, r) = mean_o M(m, r, o) / mean_o M(m, none, o) - 1

where M(m, r, o) is the level metric (MASE, RMSSE, WRMSSE...) of origin o: G < 0 means the
method improves on the base forecasts. The comparison of a foundation model F with the
reference E (ETS) is the *difference of gains*

    D(F, E, r) = G(F, r) - G(E, r)      (in percentage points)

D < 0: reconciliation helps F more than E; D > 0: it helps F less.

Two families of tests, both paired (same series, same origins):

- `origin_tests`, from `accuracy_by_level.csv` alone (no forecast cache): one unit per origin.
  Per origin, delta_o = M(F, r, o) / M(F, none, o) - M(E, r, o) / M(E, none, o). Student t on
  delta_o (the batch-means Diebold-Mariano with one block per origin, t(O - 1)), Wilcoxon on
  delta_o, and a bootstrap of D over origins.
- `series_tests`, from the forecast cache (`significance.load_losses`): the same quantities with
  the series as a second dimension. Loss differential of differences
  d = (l_F,r - l_F,none) - (l_E,r - l_E,none) for the Diebold-Mariano tests (HAC and blocks),
  Wilcoxon on per-series differences of gains (scaled metrics, so additive differences are
  comparable across series), and a two-way bootstrap (series x origins) of D.

Holm adjustment within each family (one test type x one metric).
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from .significance import dm_blocks_test, dm_test, holm, series_metric

METRICS = ("mase", "rmsse", "wrmsse")


def metrics_of(acc: pd.DataFrame) -> list[str]:
    return [m for m in METRICS if m in acc.columns and acc[m].notna().any()]


def _pivot(acc: pd.DataFrame, metric: str, level: str) -> pd.DataFrame:
    """(model, method) x origin table of one metric at one level."""
    sub = acc[acc["level"] == level]
    return sub.pivot_table(index=["model", "method"], columns="origin", values=metric)


# --------------------------------------------------------------------------- tables


def gain_table(
    acc: pd.DataFrame, models, methods, level: str = "Overall", base: str = "none"
) -> pd.DataFrame:
    """Long table: model, metric, method, error (mean over origins), base error, gain.

    Only origins where both the base and the method exist are used.
    """
    rows = []
    for metric in metrics_of(acc):
        P = _pivot(acc, metric, level)
        for model in models:
            if (model, base) not in P.index:
                continue
            b = P.loc[(model, base)]
            for method in [base, *methods]:
                if (model, method) not in P.index:
                    continue
                v = P.loc[(model, method)]
                ok = b.notna() & v.notna()
                rows.append(
                    {
                        "level": level,
                        "metric": metric,
                        "model": model,
                        "method": method,
                        "n_origins": int(ok.sum()),
                        "base": float(b[ok].mean()),
                        "error": float(v[ok].mean()),
                        "gain": float(v[ok].mean() / b[ok].mean() - 1),
                    }
                )
    return pd.DataFrame(rows)


def gain_by_level(acc: pd.DataFrame, models, methods, base: str = "none") -> pd.DataFrame:
    return pd.concat(
        [gain_table(acc, models, methods, lv, base) for lv in acc["level"].unique()],
        ignore_index=True,
    )


def gain_by_origin(
    acc: pd.DataFrame, models, methods, level: str = "Overall", base: str = "none"
) -> pd.DataFrame:
    """Per-origin gain M(m, r, o) / M(m, none, o) - 1."""
    rows = []
    for metric in metrics_of(acc):
        P = _pivot(acc, metric, level)
        for model in models:
            if (model, base) not in P.index:
                continue
            for method in methods:
                if (model, method) not in P.index:
                    continue
                g = P.loc[(model, method)] / P.loc[(model, base)] - 1
                for o, v in g.items():
                    rows.append(
                        {
                            "metric": metric,
                            "model": model,
                            "method": method,
                            "origin": o,
                            "gain": float(v),
                        }
                    )
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- tests


def _unit_tests(delta: np.ndarray) -> dict:
    """t (batch means) and Wilcoxon tests of E[delta] = 0 over units (here origins)."""
    delta = delta[np.isfinite(delta)]
    n = delta.size
    out = {"n_units": int(n), "share_neg": float(np.mean(delta < 0)) if n else np.nan}
    sd = delta.std(ddof=1) if n > 1 else 0.0
    if n > 1 and sd > 0:
        t = delta.mean() / (sd / np.sqrt(n))
        out.update(t_stat=float(t), t_p=float(2 * stats.t.sf(abs(t), n - 1)))
    else:
        out.update(t_stat=np.nan, t_p=np.nan)
    if n >= 6 and not np.all(delta == 0):
        w = stats.wilcoxon(delta, zero_method="wilcox", alternative="two-sided")
        out.update(wilcoxon_stat=float(w.statistic), wilcoxon_p=float(w.pvalue))
    else:
        out.update(wilcoxon_stat=np.nan, wilcoxon_p=np.nan)
    return out


def _boot_origins(fr, f0, er, e0, n_boot, rng) -> dict:
    """Bootstrap over origins of D = G(F) - G(E) (er, e0 None: of G(F) alone)."""
    O = fr.size

    def stat(i):
        g = fr[i].mean() / f0[i].mean() - 1
        return g if er is None else g - (er[i].mean() / e0[i].mean() - 1)

    est = stat(np.arange(O))
    reps = np.array([stat(rng.integers(0, O, O)) for _ in range(n_boot)])
    lo, hi = np.quantile(reps, [0.025, 0.975])
    p = min(1.0, 2 * min(np.mean(reps >= 0), np.mean(reps <= 0)))
    return {"estimate": float(est), "boot_lo": float(lo), "boot_hi": float(hi), "boot_p": float(p)}


def _holm_families(df: pd.DataFrame, tests) -> pd.DataFrame:
    for test in tests:
        df[f"{test}_p_holm"] = np.nan
        for _, g in df.groupby(["kind", "metric"]):
            df.loc[g.index, f"{test}_p_holm"] = holm(g[f"{test}_p"].to_numpy())
    return df


def origin_tests(
    acc: pd.DataFrame,
    models,
    methods,
    ref: str,
    level: str = "Overall",
    base: str = "none",
    n_boot: int = 4000,
    seed: int = 0,
) -> pd.DataFrame:
    """Tests with origins as units, from accuracy_by_level.csv.

    kind = "gain": G(m, r) = 0 for every model (does the method help this model?);
    kind = "diff": D(F, ref, r) = 0 for every other model (does it help F more than ref?).
    """
    rng = np.random.default_rng(seed)
    rows = []
    for metric in metrics_of(acc):
        P = _pivot(acc, metric, level)
        for method in methods:
            if (ref, method) not in P.index:
                continue
            e0, er = P.loc[(ref, base)], P.loc[(ref, method)]
            for model in models:
                if (model, method) not in P.index:
                    continue
                f0, fr = P.loc[(model, base)], P.loc[(model, method)]
                ok = (f0.notna() & fr.notna() & e0.notna() & er.notna()).to_numpy()
                F0, FR, E0, ER = (s.to_numpy()[ok] for s in (f0, fr, e0, er))
                common = {"metric": metric, "level": level, "model": model, "method": method}
                rows.append(
                    {
                        **common,
                        "kind": "gain",
                        "ref": "",
                        **_unit_tests(FR / F0 - 1),
                        **_boot_origins(FR, F0, None, None, n_boot, rng),
                    }
                )
                if model != ref:
                    rows.append(
                        {
                            **common,
                            "kind": "diff",
                            "ref": ref,
                            **_unit_tests((FR / F0) - (ER / E0)),
                            **_boot_origins(FR, F0, ER, E0, n_boot, rng),
                        }
                    )
    df = pd.DataFrame(rows)
    return _holm_families(df, ("t", "wilcoxon", "boot"))


def series_tests(
    losses: dict,
    models,
    methods,
    ref: str,
    ids,
    tags,
    h: int,
    level: str = "Overall",
    base: str = "none",
    n_boot: int = 2000,
    seed: int = 0,
) -> pd.DataFrame:
    """Same as `origin_tests`, with series and origins, from the forecast cache.

    losses[(model, method)] = (a, q) of shape (O, n, h), see `significance.load_losses`.
    """
    rng = np.random.default_rng(seed)
    pos = {u: k for k, u in enumerate(ids)}
    idx = list(range(len(ids))) if level == "Overall" else [pos[u] for u in tags[level]]
    rows = []
    for metric in ("mase", "rmsse"):
        loss = (lambda k: losses[k][0]) if metric == "mase" else (lambda k: losses[k][1])
        M = {k: series_metric(*losses[k], metric)[:, idx] for k in losses}
        for method in methods:
            if (ref, method) not in losses:
                continue
            for model in models:
                if (model, method) not in losses:
                    continue
                fr, f0 = M[(model, method)], M[(model, base)]
                lf = loss((model, method))[:, idx] - loss((model, base))[:, idx]
                pairs = [("gain", "", None, None, lf)]
                if model != ref:
                    er, e0 = M[(ref, method)], M[(ref, base)]
                    le = loss((ref, method))[:, idx] - loss((ref, base))[:, idx]
                    pairs.append(("diff", ref, er, e0, lf - le))
                for kind, r, er, e0, d in pairs:
                    d_t = np.nanmean(d, axis=1).ravel()
                    per_series = np.nanmean(fr - f0, axis=0)
                    if er is not None:
                        per_series = per_series - np.nanmean(er - e0, axis=0)
                    row = {
                        "metric": metric,
                        "level": level,
                        "model": model,
                        "method": method,
                        "kind": kind,
                        "ref": r,
                        "n_series": len(idx),
                    }
                    row.update(dm_test(d_t, h))
                    row.update(dm_blocks_test(d_t, d.shape[0]))
                    finite = per_series[np.isfinite(per_series)]
                    row["share_neg"] = float(np.mean(finite < 0))
                    if finite.size >= 6 and not np.all(finite == 0):
                        row["wilcoxon_p"] = float(stats.wilcoxon(finite).pvalue)
                    else:
                        row["wilcoxon_p"] = np.nan
                    row.update(_boot_two_way(fr, f0, er, e0, n_boot, rng))
                    rows.append(row)
    df = pd.DataFrame(rows)
    return _holm_families(df, ("dm", "dmb", "wilcoxon", "boot"))


def _boot_two_way(fr, f0, er, e0, n_boot, rng) -> dict:
    """Two-way bootstrap (origins x series) of G(F) or D = G(F) - G(E); arrays (O, n)."""
    arrs = [a for a in (fr, f0, er, e0) if a is not None]
    ok = np.all([np.isfinite(a).all(axis=0) for a in arrs], axis=0)
    fr, f0 = fr[:, ok], f0[:, ok]
    er = er[:, ok] if er is not None else None
    e0 = e0[:, ok] if e0 is not None else None
    O, n = fr.shape

    def stat(oi, si):
        g = fr[np.ix_(oi, si)].mean() / f0[np.ix_(oi, si)].mean() - 1
        if er is None:
            return g
        return g - (er[np.ix_(oi, si)].mean() / e0[np.ix_(oi, si)].mean() - 1)

    est = stat(np.arange(O), np.arange(n))
    reps = np.array([stat(rng.integers(0, O, O), rng.integers(0, n, n)) for _ in range(n_boot)])
    lo, hi = np.quantile(reps, [0.025, 0.975])
    p = min(1.0, 2 * min(np.mean(reps >= 0), np.mean(reps <= 0)))
    return {"estimate": float(est), "boot_lo": float(lo), "boot_hi": float(hi), "boot_p": float(p)}

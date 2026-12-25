"""Run one experiment: dataset x base models x reconciliation methods, evaluated per level.

Evaluation uses one or more forecast origins (rolling-origin evaluation). For origin k the
training panel is Y[:, :cutoff_k] and the test window is the next `horizon` points, with
cutoff_k = T - horizon - k * origin_step. Everything for an origin (base forecasts,
residuals for WLS-var / MinT, MASE / RMSSE scales) is computed from its training panel only.

Options of a config used for large or intermittent hierarchies (M5), all optional:

- ``dataset_kwargs``: passed to the loader (M5: ``items_per_dept``, ``seed``, ``stores``);
- ``metric_season``: lag of the naive forecast in the MASE / RMSSE scales (default: ``season``;
  the M5 competition uses 1);
- ``trim_leading_zeros``: scales computed from each series' first non-zero value (M5);
- ``wrmsse``: also report the WRMSSE of the M5 competition (column ``wrmsse``): per level, the
  RMSSE weighted by each series' dollar sales over the last 28 days of the training panel;
  "Overall" is the mean over the levels (the competition score);
- ``reconciler``: ``dense`` (default, n x n matrices) or ``lowrank`` (OLS / WLS / MinT without
  any n x n matrix, see `reconciliation.LOWRANK_METHODS`);
- ``model_kwargs.<name>.forecaster``: the entry of `FORECASTERS` that model ``<name>`` runs
  (default: ``<name>`` itself). Several variants of one forecaster (e.g. Chronos-2 in context
  with different groupings) then get their own names, hence their own cache files;
- methods may end in ``+clip0``: the reconciled forecast with negative values set to zero
  (no longer exactly coherent, but valid for sales);
- ``residuals.fitted_window``: keep only the last k fitted residuals (ETS, naive) for WLS-var
  and MinT, so that every model's covariance is estimated on as many residuals as the
  backtest gives the foundation models (``n_resid``);
- ``cache_kwargs_in_key`` (default true): the cache file name of a model with
  ``model_kwargs`` ends in a hash of them, so changing a kwarg never reuses a stale forecast.
  Set to false only for configs run before this option existed (m5_subset.yaml).

The cache keeps, besides the point forecasts and residuals, the foundation models' quantiles
(``quantiles``, ``levels``) and the one-step backtest quantiles (``resid_quantiles``).
residuals.csv records the MinT shrinkage intensity (``mint_lambda``) of every model x origin.

``seed`` (default 42) seeds `random`, NumPy and PyTorch at the start of the run, and every run
writes ``environment.json`` (package versions, git commit, GPU, Hugging Face snapshot of each
foundation model) and ``config.yaml`` next to its CSVs (see `provenance`).
"""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from . import data
from .coherence import relative_incoherence
from .forecasters import FORECASTERS, BaseForecast, base_forecast, point_from_quantiles
from .metrics import scales
from .provenance import set_seed, write_provenance
from .reconciliation import LOWRANK_METHODS, METHODS, TD_METHODS, nested_levels, shrinkage_lowrank

NEEDS_RESID = {"wls_var", "mint_shrink"}
NEEDS_HISTORY = {"td_avg_prop", "td_prop_avg"}


def to_panel(Y_df: pd.DataFrame, order) -> tuple[np.ndarray, pd.DatetimeIndex]:
    wide = Y_df.pivot(index="unique_id", columns="ds", values="y").loc[order]
    return wide.to_numpy(dtype=float), pd.DatetimeIndex(wide.columns)


def td_chain(S: np.ndarray, ids, tags, levels=None) -> list[np.ndarray]:
    """Chain of nested levels for `td_fcst_prop`, from the tags (or the `levels` named)."""
    pos = {u: i for i, u in enumerate(ids)}
    names = list(tags) if levels is None else list(levels)
    return nested_levels(S, [np.array([pos[u] for u in tags[k]]) for k in names])


def residual_config(cfg: dict) -> dict:
    return {"source": "auto", "n_resid": 36, **cfg.get("residuals", {})}


def cache_name(cfg: dict, model: str, cutoff: int) -> str:
    """File name of the cached base forecasts of `model` at `cutoff` for a config."""
    r = residual_config(cfg)
    tag = f"{model}_h{cfg['horizon']}_cut{cutoff}_{r['source']}{r['n_resid']}"
    kwargs = cfg.get("model_kwargs", {}).get(model, {})
    if kwargs and cfg.get("cache_kwargs_in_key", True):
        digest = hashlib.sha1(json.dumps(kwargs, sort_keys=True).encode()).hexdigest()[:8]
        tag += f"_k{digest}"
    return f"{tag}.npz"


def save_base(path: Path, base: BaseForecast, used: str, seconds: float) -> None:
    extra = {  # quantiles in float32: half the size, ample precision for sales
        k: (v.astype(np.float32) if k != "levels" else v)
        for k, v in (
            ("quantiles", base.quantiles),
            ("levels", base.levels),
            ("resid_quantiles", base.resid_quantiles),
        )
        if v is not None
    }
    np.savez(path, mean=base.mean, resid=base.resid, resid_source=used, seconds=seconds, **extra)


def load_base(path: Path) -> tuple[BaseForecast, str, float]:
    z = np.load(path)
    get = lambda k: z[k] if k in z.files else None
    base = BaseForecast(
        z["mean"], z["resid"], get("quantiles"), get("levels"), get("resid_quantiles")
    )
    return base, str(z["resid_source"]), float(z["seconds"])


def prepare_base(
    base: BaseForecast, used: str, cfg: dict, model: str | None = None
) -> BaseForecast:
    """Apply ``residuals.fitted_window`` (last k fitted residuals only) to a cached forecast,
    then ``point_override`` (see `repoint`).

    ``point_override.models`` (optional) limits the override to the models listed, e.g.
    mean_tail for the models whose quantile grid stops at 0.1-0.9 and mean for the others.
    Without it the override applies to every model that has quantiles."""
    k = residual_config(cfg).get("fitted_window")
    if k and used == "fitted" and base.resid.shape[1] > k:
        base = BaseForecast(
            base.mean, base.resid[:, -k:], base.quantiles, base.levels, base.resid_quantiles
        )
    po = cfg.get("point_override")
    if po and (po.get("models") is None or model in po["models"]):
        base = repoint(base, po["to"], po.get("from", "mean"))
    return base


def repoint(base: BaseForecast, to: str, old: str = "mean") -> BaseForecast:
    """Recompute the point forecast of a cached forecast from its quantiles, without the model.

    The forecast becomes ``point_from_quantiles(quantiles, levels, to)``. Backtest residuals
    (y - one-step point) are shifted by old point - new point, the one-step points coming from
    ``resid_quantiles`` with the rule ``old`` the run used. Forecasts without quantiles (ETS,
    naive, Croston) are returned unchanged.
    """
    if base.quantiles is None or base.levels is None:
        return base
    lv = np.asarray(base.levels, dtype=float)
    mean = point_from_quantiles(base.quantiles.astype(float), lv, to)
    resid = base.resid
    if base.resid_quantiles is not None:
        rq = base.resid_quantiles.astype(float)
        resid = resid + point_from_quantiles(rq, lv, old) - point_from_quantiles(rq, lv, to)
    return BaseForecast(mean, resid, base.quantiles, base.levels, base.resid_quantiles)


def load_dataset(cfg: dict, data_dir: str = "data"):
    """(Y_df, S_df, tags) of a config's dataset, with its ``dataset_kwargs``."""
    return data.load(cfg["dataset"], data_dir, **cfg.get("dataset_kwargs", {}))


def metric_scales(y_train: np.ndarray, cfg: dict) -> tuple[np.ndarray, np.ndarray]:
    """MASE and RMSSE scales of a training panel, with the options of a config."""
    return scales(
        y_train,
        cfg.get("metric_season", cfg["season"]),
        cfg.get("trim_leading_zeros", False),
    )


def level_weights(dollars: np.ndarray, cutoff: int, ids, tags, window: int = 28) -> np.ndarray:
    """WRMSSE weights (n,): dollar sales over the last `window` days of the training panel,
    normalised to sum to one within each level."""
    w = dollars[:, cutoff - window : cutoff].sum(axis=1)
    pos = {u: i for i, u in enumerate(ids)}
    out = np.zeros(len(ids))
    for members in tags.values():
        idx = np.array([pos[u] for u in members])
        tot = w[idx].sum()
        out[idx] = w[idx] / tot if tot > 0 else 1.0 / len(idx)
    return out


def reconcile(
    method: str,
    S: np.ndarray,
    base: BaseForecast,
    y_train: np.ndarray | None = None,
    chain: list[np.ndarray] | None = None,
    engine: str = "dense",
) -> np.ndarray:
    """Reconciled forecasts. Top-down needs the training panel (historical proportions) or
    the chain of nested levels (forecast proportions). ``engine="lowrank"`` computes OLS /
    WLS / MinT without n x n matrices. A ``+clip0`` suffix sets negative values to zero."""
    if method.endswith("+clip0"):
        return np.clip(
            reconcile(method[: -len("+clip0")], S, base, y_train, chain, engine), 0, None
        )
    if engine not in ("dense", "lowrank"):
        raise ValueError(f"unknown reconciler {engine!r}")
    if method == "none":
        return base.mean
    if method in TD_METHODS:
        extra = y_train if method in NEEDS_HISTORY else chain
        if extra is None:
            raise ValueError(f"{method} needs {'y_train' if method in NEEDS_HISTORY else 'chain'}")
        return TD_METHODS[method](S, base.mean, extra)
    fn = (LOWRANK_METHODS if engine == "lowrank" else METHODS)[method]
    return fn(S, base.mean, base.resid) if method in NEEDS_RESID else fn(S, base.mean)


def evaluate(
    y_pred: np.ndarray,
    y_test: np.ndarray,
    y_train: np.ndarray,
    season: int,
    ids,
    tags,
    trim_leading_zeros: bool = False,
    weights: np.ndarray | None = None,
) -> pd.DataFrame:
    """MASE and RMSSE per level (mean over its series) and over all series ("Overall").

    `season` is the lag of the naive forecast in the scales. With `weights` (see
    `level_weights`) a ``wrmsse`` column is added: per level the weighted RMSSE, and for
    "Overall" the mean of the levels' values (the M5 competition's WRMSSE).
    """
    s1, s2 = scales(y_train, season, trim_leading_zeros)
    err = y_test - y_pred
    per_series = pd.DataFrame(
        {
            "mase": np.mean(np.abs(err), axis=1) / s1,
            "rmsse": np.sqrt(np.mean(err**2, axis=1) / s2),
        },
        index=pd.Index(ids, name="unique_id"),
    )
    if weights is not None:
        per_series["w"] = weights
    rows = []
    for level, members in tags.items():
        sub = per_series.loc[list(members)]
        row = {"level": level, "mase": sub["mase"].mean(), "rmsse": sub["rmsse"].mean()}
        if weights is not None:
            row["wrmsse"] = float((sub["w"] * sub["rmsse"].fillna(0.0)).sum())
        rows.append(row)
    overall = {
        "level": "Overall",
        "mase": per_series["mase"].mean(),
        "rmsse": per_series["rmsse"].mean(),
    }
    if weights is not None:
        overall["wrmsse"] = float(np.mean([r["wrmsse"] for r in rows]))
    rows.append(overall)
    return pd.DataFrame(rows)


def origins(T: int, h: int, n_origins: int = 1, step: int | None = None) -> list[int]:
    """Cutoffs (length of each training panel), latest origin first."""
    step = h if step is None else step
    cutoffs = [T - h - k * step for k in range(n_origins)]
    if cutoffs[-1] < 2 * h:
        raise ValueError(f"{n_origins} origins with step {step} leave too little training data")
    return cutoffs


def run(cfg: dict, data_dir: str = "data", out_dir: str = "results") -> pd.DataFrame:
    set_seed(cfg.get("seed", 42))
    Y_df, S_df, tags = load_dataset(cfg, data_dir)
    ids = list(S_df.index)
    S = S_df.to_numpy(dtype=float)
    Y, dates = to_panel(Y_df, ids)
    h, season = cfg["horizon"], cfg["season"]
    metric_season = cfg.get("metric_season", season)
    trim = cfg.get("trim_leading_zeros", False)
    engine = cfg.get("reconciler", "dense")
    freq = pd.infer_freq(dates)
    rcfg = residual_config(cfg)
    cutoffs = origins(Y.shape[1], h, cfg.get("n_origins", 1), cfg.get("origin_step"))
    chain = td_chain(S, ids, tags, cfg.get("td_levels"))
    dollars = None
    if cfg.get("wrmsse"):
        from .m5 import dollar_sales

        dollars = dollar_sales(data_dir, **cfg.get("dataset_kwargs", {}))
    weights = (
        {c: level_weights(dollars, c, ids, tags) for c in cutoffs} if cfg.get("wrmsse") else {}
    )

    out = Path(out_dir) / data.label(cfg)
    (out / "cache").mkdir(parents=True, exist_ok=True)

    results, coherence_rows, resid_rows = [], [], []
    for model in cfg["models"]:
        kwargs = dict(cfg.get("model_kwargs", {}).get(model, {}))
        forecaster = FORECASTERS[kwargs.pop("forecaster", model)]
        for k, cutoff in enumerate(cutoffs):
            y_train, y_test = Y[:, :cutoff], Y[:, cutoff : cutoff + h]
            cache = out / "cache" / cache_name(cfg, model, cutoff)
            if cache.exists():
                base, used, secs = load_base(cache)
            else:
                t0 = time.perf_counter()
                base, used = base_forecast(
                    forecaster,
                    y_train,
                    h,
                    resid_source=rcfg["source"],
                    n_resid=rcfg["n_resid"],
                    season=season,
                    ids=ids,
                    dates=dates[:cutoff],
                    freq=freq,
                    **kwargs,
                )
                secs = time.perf_counter() - t0
                save_base(cache, base, used, secs)
            base = prepare_base(base, used, cfg, model)
            print(
                f"[{model}] origin {k} ({dates[cutoff].date()}): {secs:.1f}s, "
                f"residuals {used} {base.resid.shape}"
            )
            resid_rows.append(
                {
                    "model": model,
                    "origin": k,
                    "cutoff": dates[cutoff],
                    "resid_source": used,
                    "n_resid": base.resid.shape[1],
                    "seconds": secs,
                    "mint_lambda": shrinkage_lowrank(base.resid)[2],
                    "has_quantiles": base.quantiles is not None,
                }
            )

            inc = pd.Series(relative_incoherence(S, base.mean), index=ids)
            for level, members in tags.items():
                coherence_rows.append(
                    {
                        "model": model,
                        "origin": k,
                        "level": level,
                        "rel_incoherence": inc.loc[list(members)].mean(),
                    }
                )

            for method in cfg["reconciliation"]:
                y_pred = reconcile(method, S, base, y_train, chain, engine)
                res = evaluate(
                    y_pred, y_test, y_train, metric_season, ids, tags, trim, weights.get(cutoff)
                )
                res.insert(0, "origin", k)
                res.insert(0, "method", method)
                res.insert(0, "model", model)
                results.append(res)

    df = pd.concat(results, ignore_index=True)
    df.to_csv(out / "accuracy_by_level.csv", index=False)
    pd.DataFrame(coherence_rows).to_csv(out / "base_incoherence.csv", index=False)
    pd.DataFrame(resid_rows).to_csv(out / "residuals.csv", index=False)
    write_provenance(out, cfg)
    return df


def summary_table(df: pd.DataFrame, metric: str = "mase") -> pd.DataFrame:
    """Metric relative to each model's unreconciled base forecasts (< 1 means reconciliation helps).

    With several origins, the metric is first averaged over origins, then divided.
    """
    wide = df.pivot_table(index=["model", "method"], columns="level", values=metric, sort=False)
    base = wide.xs("none", level="method")
    return wide.div(base, level="model")

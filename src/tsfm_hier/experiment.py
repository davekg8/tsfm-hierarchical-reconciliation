"""Run one experiment: dataset x base models x reconciliation methods, evaluated per level.

Evaluation uses one or more forecast origins (rolling-origin evaluation). For origin k the
training panel is Y[:, :cutoff_k] and the test window is the next `horizon` points, with
cutoff_k = T - horizon - k * origin_step. Everything for an origin (base forecasts,
residuals for WLS-var / MinT, MASE / RMSSE scales) is computed from its training panel only.
"""

from __future__ import annotations

import time
from pathlib import Path

import numpy as np
import pandas as pd

from .coherence import relative_incoherence
from .data import load
from .forecasters import FORECASTERS, BaseForecast, base_forecast
from .metrics import mase, rmsse
from .reconciliation import METHODS, TD_METHODS, nested_levels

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


def reconcile(
    method: str,
    S: np.ndarray,
    base: BaseForecast,
    y_train: np.ndarray | None = None,
    chain: list[np.ndarray] | None = None,
) -> np.ndarray:
    """Reconciled forecasts. Top-down needs the training panel (historical proportions) or
    the chain of nested levels (forecast proportions)."""
    if method == "none":
        return base.mean
    if method in TD_METHODS:
        extra = y_train if method in NEEDS_HISTORY else chain
        if extra is None:
            raise ValueError(f"{method} needs {'y_train' if method in NEEDS_HISTORY else 'chain'}")
        return TD_METHODS[method](S, base.mean, extra)
    fn = METHODS[method]
    return fn(S, base.mean, base.resid) if method in NEEDS_RESID else fn(S, base.mean)


def evaluate(
    y_pred: np.ndarray, y_test: np.ndarray, y_train: np.ndarray, season: int, ids, tags
) -> pd.DataFrame:
    per_series = pd.DataFrame(
        {
            "unique_id": ids,
            "mase": [mase(y_test[i], y_pred[i], y_train[i], season) for i in range(len(ids))],
            "rmsse": [rmsse(y_test[i], y_pred[i], y_train[i], season) for i in range(len(ids))],
        }
    ).set_index("unique_id")
    rows = []
    for level, members in tags.items():
        sub = per_series.loc[list(members)]
        rows.append({"level": level, **sub.mean(skipna=True).to_dict()})
    rows.append({"level": "Overall", **per_series.mean(skipna=True).to_dict()})
    return pd.DataFrame(rows)


def origins(T: int, h: int, n_origins: int = 1, step: int | None = None) -> list[int]:
    """Cutoffs (length of each training panel), latest origin first."""
    step = h if step is None else step
    cutoffs = [T - h - k * step for k in range(n_origins)]
    if cutoffs[-1] < 2 * h:
        raise ValueError(f"{n_origins} origins with step {step} leave too little training data")
    return cutoffs


def run(cfg: dict, data_dir: str = "data", out_dir: str = "results") -> pd.DataFrame:
    Y_df, S_df, tags = load(cfg["dataset"], data_dir)
    ids = list(S_df.index)
    S = S_df.to_numpy(dtype=float)
    Y, dates = to_panel(Y_df, ids)
    h, season = cfg["horizon"], cfg["season"]
    freq = pd.infer_freq(dates)
    rcfg = {"source": "auto", "n_resid": 36, **cfg.get("residuals", {})}
    cutoffs = origins(Y.shape[1], h, cfg.get("n_origins", 1), cfg.get("origin_step"))
    chain = td_chain(S, ids, tags, cfg.get("td_levels"))

    out = Path(out_dir) / cfg["dataset"]
    (out / "cache").mkdir(parents=True, exist_ok=True)

    results, coherence_rows, resid_rows = [], [], []
    for model in cfg["models"]:
        kwargs = cfg.get("model_kwargs", {}).get(model, {})
        for k, cutoff in enumerate(cutoffs):
            y_train, y_test = Y[:, :cutoff], Y[:, cutoff : cutoff + h]
            tag = f"{model}_h{h}_cut{cutoff}_{rcfg['source']}{rcfg['n_resid']}"
            cache = out / "cache" / f"{tag}.npz"
            if cache.exists():
                z = np.load(cache)
                base = BaseForecast(z["mean"], z["resid"])
                used, secs = str(z["resid_source"]), float(z["seconds"])
            else:
                t0 = time.perf_counter()
                base, used = base_forecast(
                    FORECASTERS[model],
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
                np.savez(cache, mean=base.mean, resid=base.resid, resid_source=used, seconds=secs)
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
                y_pred = reconcile(method, S, base, y_train, chain)
                res = evaluate(y_pred, y_test, y_train, season, ids, tags)
                res.insert(0, "origin", k)
                res.insert(0, "method", method)
                res.insert(0, "model", model)
                results.append(res)

    df = pd.concat(results, ignore_index=True)
    df.to_csv(out / "accuracy_by_level.csv", index=False)
    pd.DataFrame(coherence_rows).to_csv(out / "base_incoherence.csv", index=False)
    pd.DataFrame(resid_rows).to_csv(out / "residuals.csv", index=False)
    return df


def summary_table(df: pd.DataFrame, metric: str = "mase") -> pd.DataFrame:
    """Metric relative to each model's unreconciled base forecasts (< 1 means reconciliation helps).

    With several origins, the metric is first averaged over origins, then divided.
    """
    wide = df.pivot_table(index=["model", "method"], columns="level", values=metric, sort=False)
    base = wide.xs("none", level="method")
    return wide.div(base, level="model")

"""Run one experiment: dataset x base models x reconciliation methods, evaluated per level."""

from __future__ import annotations

import time
from pathlib import Path

import numpy as np
import pandas as pd

from .coherence import relative_incoherence
from .data import load
from .forecasters import FORECASTERS, BaseForecast
from .metrics import mase, rmsse
from .reconciliation import METHODS

NEEDS_RESID = {"wls_var", "mint_shrink"}


def to_panel(Y_df: pd.DataFrame, order) -> tuple[np.ndarray, pd.DatetimeIndex]:
    wide = Y_df.pivot(index="unique_id", columns="ds", values="y").loc[order]
    return wide.to_numpy(dtype=float), pd.DatetimeIndex(wide.columns)


def reconcile(method: str, S: np.ndarray, base: BaseForecast) -> np.ndarray:
    if method == "none":
        return base.mean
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


def run(cfg: dict, data_dir: str = "data", out_dir: str = "results") -> pd.DataFrame:
    Y_df, S_df, tags = load(cfg["dataset"], data_dir)
    ids = list(S_df.index)
    S = S_df.to_numpy(dtype=float)
    Y, dates = to_panel(Y_df, ids)
    h, season = cfg["horizon"], cfg["season"]
    freq = pd.infer_freq(dates)
    y_train, y_test = Y[:, :-h], Y[:, -h:]

    out = Path(out_dir) / cfg["dataset"]
    out.mkdir(parents=True, exist_ok=True)

    results, coherence_rows = [], []
    for model in cfg["models"]:
        cache = out / f"base_{model}_h{h}.npz"
        if cache.exists():
            z = np.load(cache)
            base, secs = BaseForecast(z["mean"], z["resid"]), float(z["seconds"])
        else:
            t0 = time.perf_counter()
            base = FORECASTERS[model](
                y_train, h, season=season, ids=ids, dates=dates[:-h], freq=freq,
                **cfg.get("model_kwargs", {}).get(model, {}),
            )
            secs = time.perf_counter() - t0
            np.savez(cache, mean=base.mean, resid=base.resid, seconds=secs)
        print(f"[{model}] base forecasts in {secs:.1f}s, residuals {base.resid.shape}")

        inc = pd.Series(relative_incoherence(S, base.mean), index=ids)
        for level, members in tags.items():
            coherence_rows.append(
                {"model": model, "level": level, "rel_incoherence": inc.loc[list(members)].mean()}
            )

        for method in cfg["reconciliation"]:
            y_pred = reconcile(method, S, base)
            res = evaluate(y_pred, y_test, y_train, season, ids, tags)
            res.insert(0, "method", method)
            res.insert(0, "model", model)
            results.append(res)

    df = pd.concat(results, ignore_index=True)
    df.to_csv(out / "accuracy_by_level.csv", index=False)
    pd.DataFrame(coherence_rows).to_csv(out / "base_incoherence.csv", index=False)
    return df


def summary_table(df: pd.DataFrame, metric: str = "mase") -> pd.DataFrame:
    """Metric relative to each model's unreconciled base forecasts (< 1 means reconciliation helps)."""
    wide = df.pivot_table(index=["model", "method"], columns="level", values=metric, sort=False)
    base = wide.xs("none", level="method")
    return wide.div(base, level="model")

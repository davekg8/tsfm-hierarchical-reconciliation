"""Base forecasters.

Each forecaster takes a training panel Y (n, T) whose rows follow the order of the summing
matrix, and returns a `BaseForecast`:

- mean  : (n, h) point forecasts
- resid : (n, k) one-step-ahead in-sample residuals, used by WLS-var and MinT

Statistical models give fitted values over the whole training span. Foundation models have
no fitted values, so their residuals come from rolling one-step-ahead forecasts over the last
`n_resid` training points (each forecast only sees the past).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class BaseForecast:
    mean: np.ndarray
    resid: np.ndarray


def seasonal_naive(Y: np.ndarray, h: int, season: int, **_) -> BaseForecast:
    T = Y.shape[1]
    last = Y[:, T - season :]
    reps = int(np.ceil(h / season))
    mean = np.tile(last, reps)[:, :h]
    resid = Y[:, season:] - Y[:, :-season]
    return BaseForecast(mean, resid)


def _to_long(Y: np.ndarray, ids, dates) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "unique_id": np.repeat(np.asarray(ids), Y.shape[1]),
            "ds": np.tile(np.asarray(dates), Y.shape[0]),
            "y": Y.ravel(),
        }
    )


def _statsforecast(model, Y, h, ids, dates, freq) -> BaseForecast:
    from statsforecast import StatsForecast

    sf = StatsForecast(models=[model], freq=freq, n_jobs=-1)
    fc = sf.forecast(df=_to_long(Y, ids, dates), h=h, fitted=True)
    fitted = sf.forecast_fitted_values()
    col = repr(model)
    mean = fc.pivot(index="unique_id", columns="ds", values=col).loc[ids].to_numpy()
    fit = fitted.pivot(index="unique_id", columns="ds", values=col).loc[ids].to_numpy()
    resid = Y - fit
    resid = resid[:, ~np.isnan(resid).any(axis=0)]
    return BaseForecast(mean, resid)


def ets(Y, h, season, ids, dates, freq, **_) -> BaseForecast:
    from statsforecast.models import AutoETS

    return _statsforecast(AutoETS(season_length=season), Y, h, ids, dates, freq)


def arima(Y, h, season, ids, dates, freq, **_) -> BaseForecast:
    from statsforecast.models import AutoARIMA

    return _statsforecast(AutoARIMA(season_length=season), Y, h, ids, dates, freq)


_CHRONOS_CACHE: dict[str, object] = {}


def _chronos_pipeline(model_id: str):
    if model_id not in _CHRONOS_CACHE:
        import torch
        from chronos import BaseChronosPipeline

        device = "cuda" if torch.cuda.is_available() else "cpu"
        _CHRONOS_CACHE[model_id] = BaseChronosPipeline.from_pretrained(
            model_id, device_map=device, torch_dtype=torch.float32
        )
    return _CHRONOS_CACHE[model_id]


def _chronos_mean(pipe, contexts: list[np.ndarray], h: int, batch_size: int) -> np.ndarray:
    import torch

    out = []
    for i in range(0, len(contexts), batch_size):
        batch = [torch.tensor(c, dtype=torch.float32) for c in contexts[i : i + batch_size]]
        _, mean = pipe.predict_quantiles(batch, prediction_length=h, quantile_levels=[0.5])
        out.append(mean.cpu().numpy())
    return np.concatenate(out, axis=0)


def chronos(
    Y: np.ndarray,
    h: int,
    model_id: str = "amazon/chronos-bolt-base",
    n_resid: int = 36,
    batch_size: int = 256,
    **_,
) -> BaseForecast:
    pipe = _chronos_pipeline(model_id)
    n, T = Y.shape
    mean = _chronos_mean(pipe, list(Y), h, batch_size)

    origins = range(T - n_resid, T)
    contexts = [Y[i, :t] for t in origins for i in range(n)]
    one_step = _chronos_mean(pipe, contexts, 1, batch_size)[:, 0]
    one_step = one_step.reshape(len(origins), n).T
    resid = Y[:, T - n_resid :] - one_step
    return BaseForecast(mean, resid)


FORECASTERS = {
    "seasonal_naive": seasonal_naive,
    "ets": ets,
    "arima": arima,
    "chronos_bolt_small": lambda *a, **k: chronos(*a, model_id="amazon/chronos-bolt-small", **k),
    "chronos_bolt_base": lambda *a, **k: chronos(*a, model_id="amazon/chronos-bolt-base", **k),
}

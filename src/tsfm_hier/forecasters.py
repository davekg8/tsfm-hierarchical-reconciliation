"""Base forecasters.

Each forecaster takes a training panel Y (n, T) whose rows follow the order of the summing
matrix and returns a `BaseForecast`:

- mean  : (n, h) point forecasts
- resid : (n, k) one-step-ahead in-sample residuals ("fitted" residuals), or None when the
          model has no fitted values (foundation models used zero-shot)

Signature: ``fn(Y, h, season=..., ids=..., dates=..., freq=..., fitted=True, **kwargs)``.
With ``fitted=False`` a forecaster may skip computing its fitted residuals (used by the
backtest, which only needs the mean).

Residuals for WLS-var and MinT are built by `base_forecast`:

- ``source="fitted"``   : the model's own in-sample residuals (ETS, ARIMA, seasonal naive)
- ``source="backtest"`` : rolling one-step-ahead forecasts over the last ``n_resid`` training
                          points, see `backtest_residuals`. Works for any model, and is the
                          only option for zero-shot foundation models.
- ``source="auto"``     : fitted when available, backtest otherwise.

Chronos-2 runs in two modes:

- ``univariate``: each series is forecast on its own, like Chronos-Bolt (ablation);
- ``in_context``: the whole hierarchy (all n series, every level) is passed as a single
  multivariate input, so group attention lets every series see all the others. This is the
  "in-context" route to coherence that the project compares with a posteriori reconciliation.

Other foundation models, all zero-shot and all reduced to their median (q0.5) forecast like
Chronos, so that every model is compared at the same point forecast:

- TimesFM 2.5 (``google/timesfm-2.5-200m-pytorch``), series by series;
- TimesFM 3.0 (``google/timesfm-3.0-pytorch``), series by series or in context: like
  Chronos-2, it accepts a multivariate input and its variate attention lets every series of
  the hierarchy see the others;
- Moirai 2.0 (``Salesforce/moirai-2.0-R-small``, package ``uni2ts``), series by series.

Grouped in-context (``chronos2_in_context_grouped``, ``timesfm3_in_context_grouped``): on large
hierarchies (M5) one multivariate input with every series does not fit in GPU memory, since
attention across series grows with n^2. The panel is then cut into groups by the
``group_by`` regex applied to the ids: series whose id contains the same match form one
input (for M5, ``m5.ITEM_REGEX``: the 14 series of one item, Item + State/Item + Store/Item),
and all the series without a match form one more input (the 154 upper-level series of M5).

Intermittent demand: ``croston_sba`` (Croston with the Syntetos-Boylan correction, from
statsforecast) is a reference for the bottom of M5. It has no fitted values, so its residuals
come from the backtest, like the foundation models.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class BaseForecast:
    mean: np.ndarray
    resid: np.ndarray | None = None


def seasonal_naive(Y: np.ndarray, h: int, season: int, fitted: bool = True, **_) -> BaseForecast:
    T = Y.shape[1]
    last = Y[:, T - season :]
    reps = int(np.ceil(h / season))
    mean = np.tile(last, reps)[:, :h]
    resid = Y[:, season:] - Y[:, :-season] if fitted else None
    return BaseForecast(mean, resid)


def _to_long(Y: np.ndarray, ids, dates) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "unique_id": np.repeat(np.asarray(ids), Y.shape[1]),
            "ds": np.tile(np.asarray(dates), Y.shape[0]),
            "y": Y.ravel(),
        }
    )


def _statsforecast(model, Y, h, ids, dates, freq, fitted=True) -> BaseForecast:
    from statsforecast import StatsForecast

    sf = StatsForecast(models=[model], freq=freq, n_jobs=-1)
    fc = sf.forecast(df=_to_long(Y, ids, dates), h=h, fitted=fitted)
    col = repr(model)
    mean = fc.pivot(index="unique_id", columns="ds", values=col).loc[ids].to_numpy()
    if not fitted:
        return BaseForecast(mean)
    fit = (
        sf.forecast_fitted_values()
        .pivot(index="unique_id", columns="ds", values=col)
        .loc[ids]
        .to_numpy()
    )
    resid = Y - fit
    resid = resid[:, ~np.isnan(resid).any(axis=0)]
    return BaseForecast(mean, resid)


def ets(Y, h, season, ids, dates, freq, fitted=True, **_) -> BaseForecast:
    from statsforecast.models import AutoETS

    return _statsforecast(AutoETS(season_length=season), Y, h, ids, dates, freq, fitted)


def arima(Y, h, season, ids, dates, freq, fitted=True, **_) -> BaseForecast:
    from statsforecast.models import AutoARIMA

    return _statsforecast(AutoARIMA(season_length=season), Y, h, ids, dates, freq, fitted)


def croston_sba(Y, h, ids, dates, freq, **_) -> BaseForecast:
    from statsforecast.models import CrostonSBA

    return _statsforecast(CrostonSBA(), Y, h, ids, dates, freq, fitted=False)


def series_groups(
    n: int,
    ids,
    group_by: str | None,
    group_size: int | None = None,
    group_seed: int = 0,
) -> list[np.ndarray]:
    """Row indices of each in-context group (see the module docstring).

    group_by=None: a single group with every series. Otherwise series are grouped by the
    first match of the regex in their id, in order of first appearance; the series without a
    match form one last group.

    group_size: groups of at most this many series. With ``group_by=None`` the n series are
    shuffled (seed ``group_seed``) and cut into ceil(n / group_size) groups of near-equal size:
    a control with no hierarchical structure. With a ``group_by`` regex, each regex group larger
    than ``group_size`` is cut, in row order, into near-equal chunks.
    """
    if group_size is not None and group_size < 1:
        raise ValueError(f"group_size must be >= 1, got {group_size}")
    if group_by is None:
        if group_size is None:
            return [np.arange(n)]
        rows = np.random.default_rng(group_seed).permutation(n)
        return [np.sort(g) for g in np.array_split(rows, -(-n // group_size))]
    if ids is None:
        raise ValueError("group_by needs the series ids")
    pattern = re.compile(group_by)
    keys: dict[str, list[int]] = {}
    rest = []
    for i, u in enumerate(ids):
        hit = pattern.search(str(u))
        (keys.setdefault(hit.group(0), []) if hit else rest).append(i)
    groups = [np.array(v) for v in keys.values()] + ([np.array(rest)] if rest else [])
    if group_size is None:
        return groups
    return [c for g in groups for c in np.array_split(g, -(-len(g) // group_size))]


def _by_groups(predict, Y: np.ndarray, groups: list[np.ndarray]) -> np.ndarray:
    """Stack the (n_g, h) forecasts of `predict([Y[g] for g in groups])` back in row order."""
    parts = predict([Y[g] for g in groups])
    out = np.empty((Y.shape[0], parts[0].shape[1]))
    for g, p in zip(groups, parts):
        out[g] = p
    return out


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
    batch_size: int = 256,
    **_,
) -> BaseForecast:
    """Zero-shot Chronos(-Bolt). No fitted values: residuals come from `backtest_residuals`."""
    pipe = _chronos_pipeline(model_id)
    return BaseForecast(_chronos_mean(pipe, list(Y), h, batch_size))


def _chronos2_mean(pipe, inputs: list[np.ndarray], h: int, batch_size: int) -> np.ndarray:
    """Median forecasts, stacked to (n_series, h) whatever the number of variates per input."""
    _, mean = pipe.predict_quantiles(
        inputs, prediction_length=h, quantile_levels=[0.5], batch_size=batch_size
    )
    return np.concatenate([m.reshape(-1, h).cpu().numpy() for m in mean], axis=0)


def _device() -> str:
    import torch

    return "cuda" if torch.cuda.is_available() else "cpu"


_TIMESFM_CACHE: dict[str, object] = {}


def _timesfm25(model_id: str, batch_size: int):
    key = f"{model_id}|{batch_size}"
    if key not in _TIMESFM_CACHE:
        import timesfm

        model = timesfm.TimesFM_2p5_200M_torch.from_pretrained(model_id)
        # Settings recommended by the TimesFM 2.5 README. Contexts longer than max_context are
        # cut to their last max_context points; horizons up to max_horizon.
        model.compile(
            timesfm.ForecastConfig(
                max_context=1024,
                max_horizon=256,
                normalize_inputs=True,
                use_continuous_quantile_head=True,
                force_flip_invariance=True,
                infer_is_positive=True,
                fix_quantile_crossing=True,
                per_core_batch_size=batch_size,
            )
        )
        _TIMESFM_CACHE[key] = model
    return _TIMESFM_CACHE[key]


def _timesfm3(model_id: str, batch_size: int):
    key = f"{model_id}|{batch_size}"
    if key not in _TIMESFM_CACHE:
        import timesfm

        _TIMESFM_CACHE[key] = timesfm.TimesFM3Forecaster.from_pretrained(
            model_id, device=_device(), per_core_batch_size=batch_size
        )
    return _TIMESFM_CACHE[key]


def timesfm(
    Y: np.ndarray,
    h: int,
    version: str = "2.5",
    mode: str = "univariate",
    model_id: str | None = None,
    batch_size: int = 64,
    group_by: str | None = None,
    ids=None,
    **_,
) -> BaseForecast:
    """Zero-shot TimesFM median forecasts (point forecast = q0.5 in both versions).

    ``version="2.5"``: univariate only. ``version="3"``: ``univariate`` or ``in_context``; in
    context the whole panel Y (n, t), in the order of S, is one multivariate input, as for
    Chronos-2 (or one input per group with ``group_by``, see `series_groups`). No fitted values: residuals come from `backtest_residuals`.
    """
    if mode not in ("in_context", "univariate"):
        raise ValueError(f"unknown TimesFM mode: {mode!r}")
    if version == "2.5":
        if mode != "univariate":
            raise ValueError("TimesFM 2.5 is univariate only")
        model = _timesfm25(model_id or "google/timesfm-2.5-200m-pytorch", batch_size)
        point, _ = model.forecast(horizon=h, inputs=[np.asarray(y, dtype=np.float32) for y in Y])
        return BaseForecast(np.asarray(point, dtype=float)[:, :h])
    if version == "3":
        model = _timesfm3(model_id or "google/timesfm-3.0-pytorch", batch_size)
        if mode == "in_context":

            def predict(inputs):
                # TimesFM 3 wants the same number of variates in every input of a batch:
                # one call per group size.
                res: list = [None] * len(inputs)
                for size in sorted({len(x) for x in inputs}):
                    idx = [i for i, x in enumerate(inputs) if len(x) == size]
                    outs = model.predict_batch(
                        [inputs[i].astype(np.float32) for i in idx], horizon=h
                    )
                    for i, o in zip(idx, outs):
                        res[i] = np.asarray(o.forecast, dtype=float).reshape(-1, h)
                return res

            return BaseForecast(_by_groups(predict, Y, series_groups(Y.shape[0], ids, group_by)))
        outs = model.predict_batch([y.astype(np.float32) for y in Y], horizon=h)
        return BaseForecast(np.stack([np.asarray(o.forecast, dtype=float)[:h] for o in outs]))
    raise ValueError(f"unknown TimesFM version: {version!r}")


_MOIRAI_CACHE: dict[str, object] = {}


def moirai2(
    Y: np.ndarray,
    h: int,
    model_id: str = "Salesforce/moirai-2.0-R-small",
    batch_size: int = 256,
    **_,
) -> BaseForecast:
    """Zero-shot Moirai 2.0 median forecasts, series by series (Moirai 2.0 is univariate).

    The context length is set to the length of Y, so no padding is added. No fitted values:
    residuals come from `backtest_residuals`.
    """
    from uni2ts.model.moirai2 import Moirai2Forecast, Moirai2Module

    if model_id not in _MOIRAI_CACHE:
        _MOIRAI_CACHE[model_id] = Moirai2Module.from_pretrained(model_id)
    module = _MOIRAI_CACHE[model_id]
    model = Moirai2Forecast(
        module=module,
        prediction_length=h,
        context_length=Y.shape[1],
        target_dim=1,
        feat_dynamic_real_dim=0,
        past_feat_dynamic_real_dim=0,
    ).to(_device())
    q = list(module.quantile_levels).index(0.5)
    out = []
    for i in range(0, Y.shape[0], batch_size):
        pred = model.predict([y.astype(np.float32) for y in Y[i : i + batch_size]])
        out.append(pred[:, q, :h])  # (batch, quantiles, h)
    return BaseForecast(np.concatenate(out, axis=0).astype(float))


def clip_outliers(Y: np.ndarray, k: float = 5.0, season: int = 12) -> np.ndarray:
    """Replace isolated upward spikes in the context Y (n, t) by a robust baseline.

    For each point, the baseline is the larger of the median of the previous 12 points and the
    median of the same season in the previous 3 years. A point is a spike when it exceeds its
    baseline by more than k times the mean absolute level of its series; it is then replaced
    by the baseline. Only the model's input changes: targets and MASE/RMSSE scales do not.
    Rows are treated independently, so a cleaned context is no longer exactly coherent.
    """
    t = Y.shape[1]
    Z = Y.copy()
    scale = np.nanmean(np.abs(Y), axis=1)
    for j in range(season, t):
        local = np.median(Y[:, max(0, j - 12) : j], axis=1)
        lags = [j - season * m for m in (1, 2, 3) if j - season * m >= 0]
        seasonal = np.median(Y[:, lags], axis=1)
        base = np.maximum(local, seasonal)
        spike = Y[:, j] - base > k * scale
        Z[spike, j] = base[spike]
    return Z


def chronos2(
    Y: np.ndarray,
    h: int,
    model_id: str = "amazon/chronos-2",
    mode: str = "in_context",
    batch_size: int = 256,
    clip_spikes: float | None = None,
    group_by: str | None = None,
    group_size: int | None = None,
    group_seed: int = 0,
    ids=None,
    **_,
) -> BaseForecast:
    """Chronos-2 base forecasts.

    In ``in_context`` mode each call gets one input of shape (n, t): the rows of Y in the order
    of S, so Chronos-2 forecasts the whole hierarchy jointly. The model never sees S itself, so
    the forecasts are not coherent by construction; we measure how close they get. No fitted
    values: `backtest_residuals` calls this function once per origin, so in ``in_context`` mode
    the one-step residuals are also computed in context (one (n, t) input per origin).

    ``group_by``: in ``in_context`` mode, one input per group of series (see `series_groups`)
    instead of one input with the whole hierarchy; ``group_size`` caps the size of the groups,
    or alone gives random groups of that size (see `series_groups`).

    ``clip_spikes``: if set, isolated spikes in the context are removed first, with this k
    (see `clip_outliers`).
    """
    if mode not in ("in_context", "univariate"):
        raise ValueError(f"unknown Chronos-2 mode: {mode!r}")
    pipe = _chronos_pipeline(model_id)
    if clip_spikes is not None:
        Y = clip_outliers(Y, clip_spikes)
    if mode == "in_context":
        groups = series_groups(Y.shape[0], ids, group_by, group_size, group_seed)
        bs = max(batch_size, max(len(g) for g in groups))

        def predict(inputs):
            _, mean = pipe.predict_quantiles(
                inputs, prediction_length=h, quantile_levels=[0.5], batch_size=bs
            )
            return [m.reshape(-1, h).cpu().numpy() for m in mean]

        return BaseForecast(_by_groups(predict, Y, groups))
    return BaseForecast(_chronos2_mean(pipe, list(Y), h, batch_size))


def with_clipped_context(fn, k: float = 5.0):
    """Wrap a forecaster so that it sees a context cleaned by `clip_outliers`.

    Fitted residuals (ETS, naive) are recomputed against the raw series, so WLS-var and MinT
    see the model's real in-sample errors, spikes included. Backtest residuals already compare
    with the raw targets, since each origin's context is cleaned and the target is not.
    """

    def wrapped(Y: np.ndarray, h: int, **kwargs) -> BaseForecast:
        season = kwargs.get("season") or 12
        Yc = clip_outliers(Y, k, season)
        base = fn(Yc, h, **kwargs)
        if base.resid is not None:
            m = base.resid.shape[1]
            fit = Yc[:, -m:] - base.resid
            base = BaseForecast(base.mean, Y[:, -m:] - fit)
        return base

    return wrapped


FORECASTERS = {
    "seasonal_naive": seasonal_naive,
    "ets": ets,
    "arima": arima,
    "chronos_bolt_small": lambda *a, **k: chronos(*a, model_id="amazon/chronos-bolt-small", **k),
    "chronos_bolt_base": lambda *a, **k: chronos(*a, model_id="amazon/chronos-bolt-base", **k),
    "chronos2_in_context": lambda *a, **k: chronos2(*a, mode="in_context", **k),
    "chronos2_univariate": lambda *a, **k: chronos2(*a, mode="univariate", **k),
    # Same models with isolated spikes removed from the context, to test robustness.
    "chronos2_in_context_clip": lambda *a, **k: chronos2(
        *a, mode="in_context", clip_spikes=5.0, **k
    ),
    "chronos2_univariate_clip": lambda *a, **k: chronos2(
        *a, mode="univariate", clip_spikes=5.0, **k
    ),
    "timesfm25": lambda *a, **k: timesfm(*a, version="2.5", **k),
    "timesfm3_univariate": lambda *a, **k: timesfm(*a, version="3", mode="univariate", **k),
    "timesfm3_in_context": lambda *a, **k: timesfm(*a, version="3", mode="in_context", **k),
    "moirai2_small": moirai2,
    "croston_sba": croston_sba,
    # In context by groups of series (pass group_by in model_kwargs; see series_groups)
    "chronos2_in_context_grouped": lambda *a, **k: chronos2(*a, mode="in_context", **k),
    "timesfm3_in_context_grouped": lambda *a, **k: timesfm(*a, version="3", mode="in_context", **k),
}
# Every base model with a cleaned context, for a fair comparison with chronos2_*_clip.
for _name in (
    "seasonal_naive",
    "ets",
    "chronos_bolt_small",
    "timesfm25",
    "timesfm3_univariate",
    "timesfm3_in_context",
    "moirai2_small",
):
    FORECASTERS[f"{_name}_clip"] = with_clipped_context(FORECASTERS[_name])

RESID_SOURCES = ("auto", "fitted", "backtest")


def backtest_residuals(fn, Y: np.ndarray, n_resid: int, dates=None, **kwargs) -> np.ndarray:
    """Rolling one-step-ahead residuals over the last `n_resid` points of the panel Y (n, T).

    For each origin t in T-n_resid .. T-1 the model forecasts y_t from Y[:, :t] only, so no
    residual uses information from its own target or later. Returns (n, n_resid) with
    column j = y_{T-n_resid+j} - forecast. The model is called once per origin (all series
    in one batch); statistical models are refitted at every origin.
    """
    n, T = Y.shape
    if not 0 < n_resid < T:
        raise ValueError(
            f"n_resid must be in [1, {T - 1}] for a panel of length {T}, got {n_resid}"
        )
    preds = np.empty((n, n_resid))
    for j, t in enumerate(range(T - n_resid, T)):
        d = None if dates is None else dates[:t]
        preds[:, j] = fn(Y[:, :t], 1, dates=d, fitted=False, **kwargs).mean[:, 0]
    return Y[:, T - n_resid :] - preds


def base_forecast(
    fn, Y: np.ndarray, h: int, resid_source: str = "auto", n_resid: int = 36, dates=None, **kwargs
) -> tuple[BaseForecast, str]:
    """Base forecasts and residuals for one training panel.

    Returns the forecast and the residual source actually used ("fitted" or "backtest").
    """
    if resid_source not in RESID_SOURCES:
        raise ValueError(f"resid_source must be one of {RESID_SOURCES}, got {resid_source!r}")
    base = fn(Y, h, dates=dates, fitted=resid_source != "backtest", **kwargs)
    if resid_source == "fitted" and base.resid is None:
        raise ValueError("this model has no fitted values; use resid_source='backtest' or 'auto'")
    if resid_source == "backtest" or base.resid is None:
        base.resid = backtest_residuals(fn, Y, n_resid, dates=dates, **kwargs)
        return base, "backtest"
    return base, "fitted"

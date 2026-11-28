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
    """Point forecasts (``mean``), residuals and, for the foundation models, quantiles.

    quantiles       : (n, Q, h) forecast quantiles at ``levels`` (the model's own grid)
    resid_quantiles : (n, Q, k) one-step quantiles of the backtest behind ``resid``, so that
                      residuals can be rebuilt for another point forecast (see
                      `point_from_quantiles`) without calling the model again
    """

    mean: np.ndarray
    resid: np.ndarray | None = None
    quantiles: np.ndarray | None = None
    levels: np.ndarray | None = None
    resid_quantiles: np.ndarray | None = None


POINTS = ("median", "mean", "mean_tail")


def point_from_quantiles(q: np.ndarray, levels, how: str = "mean") -> np.ndarray:
    """Point forecast from quantiles q (n, Q, ...) at increasing ``levels`` (axis 1).

    ``median``: the quantile at 0.5 (linear interpolation if 0.5 is not on the grid).
    ``mean``: the integral of the quantile function over (0, 1), E[Y] = int_0^1 Q(p) dp,
    with Q linear between the levels and flat beyond the first and last level (trapezoids).
    On a grid that stops at 0.9 the flat right tail underestimates the mean of a skewed law
    (on 0.01 ... 0.99 an exponential law gives 1.008 for 1), but unlike the median it adds up
    across series: on intermittent sales (M5) the median of most bottom series is
    0 and their sum falls far below the total.
    """
    lv = np.asarray(levels, dtype=float)
    q = np.asarray(q, dtype=float)
    if how == "median":
        j = int(np.searchsorted(lv, 0.5))
        if j < len(lv) and np.isclose(lv[j], 0.5):
            return q[:, j]
        w = (0.5 - lv[j - 1]) / (lv[j] - lv[j - 1])
        return (1 - w) * q[:, j - 1] + w * q[:, j]
    if how not in ("mean", "mean_tail"):
        raise ValueError(f"point must be one of {POINTS}, got {how!r}")
    shape = (1, -1) + (1,) * (q.ndim - 2)
    mid = 0.5 * (q[:, 1:] + q[:, :-1]) * np.diff(lv).reshape(shape)
    if how == "mean" or len(lv) < 2:
        return q[:, 0] * lv[0] + mid.sum(axis=1) + q[:, -1] * (1 - lv[-1])
    return mid.sum(axis=1) + _tail_integrals(q, lv)


def _tail_integrals(q: np.ndarray, lv: np.ndarray) -> np.ndarray:
    """Integrals of the quantile function below the first and above the last level, with
    exponential tails (``mean_tail``) instead of flat ones.

    Right tail: Q(p) = Q(p_K) + b log((1 - p_K) / (1 - p)) for p > p_K, with b fitted on the
    last two levels, b = (Q(p_K) - Q(p_K-1)) / log((1 - p_K-1) / (1 - p_K)); its integral is
    (1 - p_K) (Q(p_K) + b): b is the mean excess beyond the last quantile. Left tail: the
    mirror image, Q(p) = Q(p_1) - a log(p_1 / p), integral p_1 (Q(p_1) - a), floored at 0
    when Q(p_1) >= 0 (sales cannot be negative). On a grid 0.1 ... 0.9 the flat right tail
    of ``mean`` drops the mass beyond q0.9, which carries much of the mean of skewed
    intermittent sales (M5): the bottom series then sum to ~86 % of the total.
    """
    p1, p2, pk1, pk = lv[0], lv[1], lv[-2], lv[-1]
    b = np.maximum(q[:, -1] - q[:, -2], 0.0) / np.log((1 - pk1) / (1 - pk))
    a = np.maximum(q[:, 1] - q[:, 0], 0.0) / np.log(p2 / p1)
    low = q[:, 0] - a
    low = np.where(q[:, 0] >= 0, np.maximum(low, 0.0), low)
    return p1 * low + (1 - pk) * (q[:, -1] + b)


def _with_point(q: np.ndarray, levels, point: str) -> BaseForecast:
    """BaseForecast from quantiles (n, Q, h): point forecast and the quantiles kept."""
    lv = np.asarray(levels, dtype=float)
    order = np.argsort(lv)
    q, lv = np.asarray(q, dtype=float)[:, order], lv[order]
    return BaseForecast(point_from_quantiles(q, lv, point), quantiles=q, levels=lv)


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
    """Stack the (n_g, ...) forecasts of `predict([Y[g] for g in groups])` back in row order."""
    parts = predict([Y[g] for g in groups])
    out = np.empty((Y.shape[0], *parts[0].shape[1:]))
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


def _chronos_quantiles(pipe, contexts: list[np.ndarray], h: int, batch_size: int) -> np.ndarray:
    """Chronos-Bolt quantiles (n, Q, h) on the model's own grid ``pipe.quantiles``."""
    import torch

    out = []
    for i in range(0, len(contexts), batch_size):
        batch = [torch.tensor(c, dtype=torch.float32) for c in contexts[i : i + batch_size]]
        q, _ = pipe.predict_quantiles(
            batch, prediction_length=h, quantile_levels=list(pipe.quantiles)
        )
        out.append(q.cpu().numpy().transpose(0, 2, 1))  # (b, h, Q) -> (b, Q, h)
    return np.concatenate(out, axis=0)


def chronos(
    Y: np.ndarray,
    h: int,
    model_id: str = "amazon/chronos-bolt-base",
    batch_size: int = 256,
    point: str = "median",
    **_,
) -> BaseForecast:
    """Zero-shot Chronos(-Bolt). No fitted values: residuals come from `backtest_residuals`."""
    pipe = _chronos_pipeline(model_id)
    q = _chronos_quantiles(pipe, list(Y), h, batch_size)
    return _with_point(q, pipe.quantiles, point)


def _chronos2_quantiles(pipe, inputs: list[np.ndarray], h: int, batch_size: int) -> list:
    """Chronos-2 quantiles, one (n_variates, Q, h) array per input, grid ``pipe.quantiles``."""
    q, _ = pipe.predict_quantiles(
        inputs, prediction_length=h, quantile_levels=list(pipe.quantiles), batch_size=batch_size
    )
    return [x.reshape(-1, h, len(pipe.quantiles)).cpu().numpy().transpose(0, 2, 1) for x in q]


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
    point: str = "median",
    **_,
) -> BaseForecast:
    """Zero-shot TimesFM forecasts: quantiles q0.1 ... q0.9, point forecast from them
    (``point="median"`` is q0.5, the library's own point forecast, in both versions).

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
        _, qf = model.forecast(horizon=h, inputs=[np.asarray(y, dtype=np.float32) for y in Y])
        # qf (n, h, 10): channel 0 is the mean head, channels 1..9 are q0.1 ... q0.9
        q = np.asarray(qf, dtype=float)[:, :h, 1:].transpose(0, 2, 1)
        return _with_point(q, np.arange(1, 10) / 10, point)
    if version == "3":
        model = _timesfm3(model_id or "google/timesfm-3.0-pytorch", batch_size)
        levels = list(
            getattr(getattr(model, "config", None), "quantiles", None) or np.arange(1, 10) / 10
        )

        def qarr(o, rows: int) -> np.ndarray:  # o.quantiles: (h, Q) or (rows, h, Q)
            return (
                np.asarray(o.quantiles, dtype=float)
                .reshape(rows, -1, len(levels))[:, :h]
                .transpose(0, 2, 1)
            )

        if mode == "in_context":

            def predict(inputs):
                # TimesFM 3 wants the same number of variates in every input of a batch:
                # one call per group size.
                res: list = [None] * len(inputs)
                for size in sorted({len(x) for x in inputs}):
                    idx = [i for i, x in enumerate(inputs) if len(x) == size]
                    outs = model.predict_batch(
                        [inputs[i].astype(np.float32) for i in idx],
                        horizon=h,
                        return_quantiles=True,
                    )
                    for i, o in zip(idx, outs):
                        res[i] = qarr(o, size)
                return res

            q = _by_groups(predict, Y, series_groups(Y.shape[0], ids, group_by))
            return _with_point(q, levels, point)
        outs = model.predict_batch(
            [y.astype(np.float32) for y in Y], horizon=h, return_quantiles=True
        )
        return _with_point(np.concatenate([qarr(o, 1) for o in outs]), levels, point)
    raise ValueError(f"unknown TimesFM version: {version!r}")


_MOIRAI_CACHE: dict[str, object] = {}


def moirai2(
    Y: np.ndarray,
    h: int,
    model_id: str = "Salesforce/moirai-2.0-R-small",
    batch_size: int = 256,
    point: str = "median",
    **_,
) -> BaseForecast:
    """Zero-shot Moirai 2.0 forecasts (quantiles, point forecast from them), series by series (Moirai 2.0 is univariate).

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
    out = []
    for i in range(0, Y.shape[0], batch_size):
        pred = model.predict([y.astype(np.float32) for y in Y[i : i + batch_size]])
        out.append(np.asarray(pred)[:, :, :h])  # (batch, quantiles, h)
    return _with_point(np.concatenate(out, axis=0), list(module.quantile_levels), point)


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
    point: str = "median",
    **_,
) -> BaseForecast:
    """Chronos-2 base forecasts (quantiles on the model's grid, point forecast from them).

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

        q = _by_groups(lambda x: _chronos2_quantiles(pipe, x, h, bs), Y, groups)
        return _with_point(q, pipe.quantiles, point)
    q = np.concatenate(_chronos2_quantiles(pipe, list(Y), h, batch_size), axis=0)
    return _with_point(q, pipe.quantiles, point)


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
            base.resid = Y[:, -m:] - fit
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

# Point forecast = mean of the quantile function instead of the median (see
# point_from_quantiles), for every foundation model used on M5. Quantiles are kept as well.
TSFM_MEAN = (
    "chronos_bolt_base",
    "chronos2_in_context_grouped",
    "chronos2_univariate",
    "timesfm25",
    "timesfm3_univariate",
    "timesfm3_in_context_grouped",
    "moirai2_small",
)


def _mean_point(fn):
    return lambda *a, **k: fn(*a, **{"point": "mean", **k})


for _name in TSFM_MEAN:
    FORECASTERS[f"{_name}_mean"] = _mean_point(FORECASTERS[_name])

# TourismLarge in mean (27/11): the cleaned foundation models of tourism_12origins.yaml and
# tourism_tsfm_zoo.yaml (all run in median), rerun with the mean of their quantiles, quantiles
# kept in the cache. mean_tail for the 0.1-0.9 grids is applied afterwards from the cache
# (point_override with a list of models, configs/tourism_mean_tail.yaml).
TSFM_MEAN_TOURISM = (
    "chronos_bolt_small_clip",
    "chronos2_in_context_clip",
    "chronos2_univariate_clip",
    "timesfm25_clip",
    "timesfm3_univariate_clip",
    "timesfm3_in_context_clip",
    "moirai2_small_clip",
)
for _name in TSFM_MEAN_TOURISM:
    FORECASTERS[f"{_name}_mean"] = _mean_point(FORECASTERS[_name])

RESID_SOURCES = ("auto", "fitted", "backtest")


def backtest_residuals(
    fn, Y: np.ndarray, n_resid: int, dates=None, keep_quantiles: bool = False, **kwargs
):
    """Rolling one-step-ahead residuals over the last `n_resid` points of the panel Y (n, T).

    For each origin t in T-n_resid .. T-1 the model forecasts y_t from Y[:, :t] only, so no
    residual uses information from its own target or later. Returns (n, n_resid) with
    column j = y_{T-n_resid+j} - forecast. The model is called once per origin (all series
    in one batch); statistical models are refitted at every origin.

    keep_quantiles=True returns (residuals, quantiles) where quantiles (n, Q, n_resid) are the
    one-step quantiles (None if the model gives none).
    """
    n, T = Y.shape
    if not 0 < n_resid < T:
        raise ValueError(
            f"n_resid must be in [1, {T - 1}] for a panel of length {T}, got {n_resid}"
        )
    preds = np.empty((n, n_resid))
    qs = []
    for j, t in enumerate(range(T - n_resid, T)):
        d = None if dates is None else dates[:t]
        b = fn(Y[:, :t], 1, dates=d, fitted=False, **kwargs)
        preds[:, j] = b.mean[:, 0]
        if b.quantiles is not None:
            qs.append(b.quantiles[:, :, 0])
    resid = Y[:, T - n_resid :] - preds
    if not keep_quantiles:
        return resid
    return resid, (np.stack(qs, axis=2) if len(qs) == n_resid else None)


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
        base.resid, base.resid_quantiles = backtest_residuals(
            fn, Y, n_resid, dates=dates, keep_quantiles=True, **kwargs
        )
        return base, "backtest"
    return base, "fitted"

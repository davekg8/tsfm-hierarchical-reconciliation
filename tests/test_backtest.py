"""Backtest residuals and the rolling-origin experiment loop, on a synthetic hierarchy."""

import numpy as np
import pandas as pd
import pytest
from test_reconciliation import S

from tsfm_hier import experiment
from tsfm_hier.coherence import incoherence
from tsfm_hier.forecasters import (
    FORECASTERS,
    BaseForecast,
    backtest_residuals,
    base_forecast,
    seasonal_naive,
)

IDS = ["Total", "A", "B", "AA", "AB", "BA", "BB"]
T = 60


def synthetic_panel(seed=0):
    rng = np.random.default_rng(seed)
    t = np.arange(T)
    bottom = 20 + 5 * np.sin(2 * np.pi * t / 12) + rng.gamma(4, 1, size=(4, T))
    return S @ bottom


def last_value(Y, h, fitted=True, **_):
    """A zero-shot-like model: no fitted values."""
    return BaseForecast(np.repeat(Y[:, -1:], h, axis=1))


def test_backtest_matches_seasonal_naive_fitted_residuals():
    Y = synthetic_panel()
    fitted = seasonal_naive(Y, 1, season=12).resid
    bt = backtest_residuals(seasonal_naive, Y, 24, season=12)
    assert np.allclose(bt, fitted[:, -24:])


def test_backtest_only_sees_the_past():
    Y = synthetic_panel()
    seen = []

    def spy(Ytr, h, **kw):
        seen.append(Ytr.shape[1])
        return last_value(Ytr, h)

    r = backtest_residuals(spy, Y, 10)
    assert seen == list(range(T - 10, T))
    assert np.allclose(r, Y[:, -10:] - Y[:, -11:-1])


def test_base_forecast_sources():
    Y = synthetic_panel()
    base, used = base_forecast(last_value, Y, 6, n_resid=12)
    assert used == "backtest" and base.resid.shape == (7, 12)
    base, used = base_forecast(seasonal_naive, Y, 6, n_resid=12, season=12)
    assert used == "fitted" and base.resid.shape == (7, T - 12)
    base, used = base_forecast(seasonal_naive, Y, 6, "backtest", n_resid=12, season=12)
    assert used == "backtest" and base.resid.shape == (7, 12)
    with pytest.raises(ValueError):
        base_forecast(last_value, Y, 6, "fitted")


def test_origins():
    assert experiment.origins(100, 12) == [88]
    assert experiment.origins(100, 12, 3) == [88, 76, 64]
    assert experiment.origins(100, 12, 3, step=1) == [88, 87, 86]
    with pytest.raises(ValueError):
        experiment.origins(50, 12, 4)


def test_run_rolling_origins_without_leakage(tmp_path, monkeypatch):
    Y = synthetic_panel()
    dates = pd.date_range("2000-01-01", periods=T, freq="MS")
    Y_df = pd.DataFrame(
        {"unique_id": np.repeat(IDS, T), "ds": np.tile(dates, len(IDS)), "y": Y.ravel()}
    )
    S_df = pd.DataFrame(S, index=IDS)
    tags = {"Total": ["Total"], "Mid": ["A", "B"], "Bottom": ["AA", "AB", "BA", "BB"]}
    monkeypatch.setattr(experiment, "load_dataset", lambda cfg, d: (Y_df, S_df, tags))

    calls = []

    def fake_tsfm(Ytr, h, dates=None, **kw):
        assert len(dates) == Ytr.shape[1]
        calls.append(Ytr.shape[1])
        return last_value(Ytr, h)

    monkeypatch.setitem(FORECASTERS, "fake_tsfm", fake_tsfm)
    captured = []
    real_reconcile = experiment.reconcile

    def spy_reconcile(method, S_, base, y_train=None, chain=None, engine="dense"):
        # Top-down's historical proportions only see the training panel of the origin.
        assert y_train.shape[1] in (54, 48, 42)
        y = real_reconcile(method, S_, base, y_train, chain, engine)
        captured.append((method, y))
        return y

    monkeypatch.setattr(experiment, "reconcile", spy_reconcile)

    cfg = {
        "dataset": "Synthetic",
        "horizon": 6,
        "season": 12,
        "n_origins": 3,
        "origin_step": 6,
        "models": ["seasonal_naive", "fake_tsfm"],
        "residuals": {"source": "auto", "n_resid": 12},
        "reconciliation": [
            "none",
            "bu",
            "ols",
            "wls_struct",
            "wls_var",
            "mint_shrink",
            "td_avg_prop",
            "td_prop_avg",
            "td_fcst_prop",
        ],
    }
    df = experiment.run(cfg, data_dir=str(tmp_path), out_dir=str(tmp_path))

    cutoffs = [54, 48, 42]
    # Base forecast at each cutoff, then one call per backtest origin, never beyond the cutoff.
    expected = []
    for c in cutoffs:
        expected += [c] + list(range(c - 12, c))
    assert calls == expected

    assert set(df["origin"]) == {0, 1, 2}
    assert len(df) == 2 * 3 * 9 * (len(tags) + 1)
    assert df[["mase", "rmsse"]].notna().all().all()
    for method, y in captured:
        if method != "none":
            assert np.allclose(incoherence(S, y), 0, atol=1e-8)

    resid = pd.read_csv(tmp_path / "Synthetic" / "residuals.csv")
    assert set(resid.loc[resid.model == "fake_tsfm", "resid_source"]) == {"backtest"}
    assert set(resid.loc[resid.model == "seasonal_naive", "resid_source"]) == {"fitted"}

    # Second run hits the cache: the model is not called again.
    calls.clear()
    experiment.run(cfg, data_dir=str(tmp_path), out_dir=str(tmp_path))
    assert calls == []

    rel = experiment.summary_table(df, "rmsse")
    assert np.allclose(rel.xs("none", level="method"), 1.0)


def test_chronos2_in_context_backtest_passes_whole_hierarchy(monkeypatch):
    """Each one-step backtest forecast of Chronos-2 in context gets one (n, t) input."""
    from tsfm_hier import forecasters

    class FakeTensor:
        def __init__(self, a):
            self.a = a

        def reshape(self, *s):
            return FakeTensor(self.a.reshape(*s))

        def cpu(self):
            return self

        def numpy(self):
            return self.a

    shapes = []

    class FakePipe:
        quantiles = (0.1, 0.5, 0.9)

        def predict_quantiles(self, inputs, prediction_length, quantile_levels, batch_size):
            shapes.append([np.shape(x) for x in inputs])
            last = [np.repeat(np.atleast_2d(x)[:, -1:], prediction_length, axis=1) for x in inputs]
            # (n_variates, h, Q): last value -1, last value, last value +1
            qs = [FakeTensor(m[:, :, None] + np.array([-1.0, 0.0, 1.0])) for m in last]
            return qs, [FakeTensor(m) for m in last]

    monkeypatch.setattr(forecasters, "_chronos_pipeline", lambda model_id: FakePipe())
    Y = synthetic_panel()
    base, used = base_forecast(FORECASTERS["chronos2_in_context"], Y, 6, n_resid=5)
    assert used == "backtest"
    assert shapes == [[(7, T)]] + [[(7, t)] for t in range(T - 5, T)]
    assert np.allclose(base.resid, Y[:, -5:] - Y[:, -6:-1])
    assert base.quantiles.shape == (7, 3, 6) and base.resid_quantiles.shape == (7, 3, 5)
    assert np.allclose(base.resid_quantiles[:, 1], Y[:, -6:-1])


def test_clip_outliers_removes_isolated_spike_only():
    from tsfm_hier.forecasters import clip_outliers

    rng = np.random.default_rng(0)
    months = np.arange(60)
    Y = 100 + 30 * np.sin(2 * np.pi * months / 12) + 5 * rng.standard_normal((3, 60))
    Y[1, -1] = 1500.0  # isolated spike at the last observed point
    Z = clip_outliers(Y, k=5.0)
    assert Z[1, -1] < 200
    np.testing.assert_array_equal(Z[:, :-1], Y[:, :-1])
    np.testing.assert_array_equal(Z[[0, 2]], Y[[0, 2]])


def test_with_clipped_context_keeps_raw_fitted_residuals():
    from tsfm_hier.forecasters import seasonal_naive, with_clipped_context

    rng = np.random.default_rng(1)
    months = np.arange(60)
    Y = 100 + 30 * np.sin(2 * np.pi * months / 12) + 5 * rng.standard_normal((2, 60))
    Y[0, 40] = 2000.0  # spike inside the context
    raw = seasonal_naive(Y, 12, season=12)
    clean = with_clipped_context(seasonal_naive)(Y, 12, season=12)
    # The cleaned model forecasts from the cleaned context...
    np.testing.assert_allclose(clean.mean, raw.mean)  # spike is not in the last season
    # ...but its residuals are measured against the raw series, spike included.
    assert clean.resid[0, 40 - 12] > 1000
    np.testing.assert_allclose(clean.resid[1], raw.resid[1])


def test_run_model_alias_uses_named_forecaster_and_own_cache(tmp_path, monkeypatch):
    """model_kwargs.<name>.forecaster: two variants of one forecaster, each with its kwargs."""
    Y = synthetic_panel()
    dates = pd.date_range("2000-01-01", periods=T, freq="MS")
    Y_df = pd.DataFrame(
        {"unique_id": np.repeat(IDS, T), "ds": np.tile(dates, len(IDS)), "y": Y.ravel()}
    )
    tags = {"Total": ["Total"], "Mid": ["A", "B"], "Bottom": ["AA", "AB", "BA", "BB"]}
    monkeypatch.setattr(
        experiment, "load_dataset", lambda cfg, d: (Y_df, pd.DataFrame(S, index=IDS), tags)
    )
    seen = []

    def fake(Ytr, h, shift=0.0, **_):
        seen.append(shift)
        return BaseForecast(np.repeat(Ytr[:, -1:], h, axis=1) + shift)

    monkeypatch.setitem(FORECASTERS, "fake", fake)
    cfg = {
        "dataset": "Synthetic",
        "horizon": 6,
        "season": 12,
        "models": ["v0", "v1"],
        "model_kwargs": {"v0": {"forecaster": "fake"}, "v1": {"forecaster": "fake", "shift": 1.0}},
        "residuals": {"source": "backtest", "n_resid": 4},
        "reconciliation": ["none"],
    }
    experiment.run(cfg, data_dir=str(tmp_path), out_dir=str(tmp_path))
    assert set(seen) == {0.0, 1.0}
    cache = sorted(p.name.split("_h")[0] for p in (tmp_path / "Synthetic" / "cache").iterdir())
    assert cache == ["v0", "v1"]
    assert cfg["model_kwargs"]["v1"]["forecaster"] == "fake"  # config left untouched


def test_mean_tail_recovers_skewed_mean():
    """mean_tail on a 0.1 ... 0.9 grid gets close to the true mean of an exponential law."""
    from scipy import stats

    from tsfm_hier.forecasters import point_from_quantiles

    lv = np.arange(1, 10) / 10
    q = stats.expon().ppf(lv)[None, :]
    assert point_from_quantiles(q, lv, "mean")[0] < 0.92
    assert abs(point_from_quantiles(q, lv, "mean_tail")[0] - 1.0) < 0.01
    sym = stats.norm(5, 1).ppf(lv)[None, :]
    assert abs(point_from_quantiles(sym, lv, "mean_tail")[0] - 5.0) < 1e-9


def test_repoint_shifts_backtest_residuals():
    from tsfm_hier.experiment import repoint
    from tsfm_hier.forecasters import BaseForecast, point_from_quantiles

    rng = np.random.default_rng(0)
    lv = np.arange(1, 10) / 10
    q = np.sort(rng.gamma(0.5, 2.0, size=(4, 9, 3)), axis=1)
    rq = np.sort(rng.gamma(0.5, 2.0, size=(4, 9, 5)), axis=1)
    y = rng.poisson(1.0, size=(4, 5)).astype(float)
    old = BaseForecast(point_from_quantiles(q, lv), y - point_from_quantiles(rq, lv), q, lv, rq)
    new = repoint(old, "mean_tail")
    np.testing.assert_allclose(new.mean, point_from_quantiles(q, lv, "mean_tail"))
    np.testing.assert_allclose(new.resid, y - point_from_quantiles(rq, lv, "mean_tail"))
    assert repoint(BaseForecast(old.mean, old.resid), "mean_tail").mean is old.mean


def test_point_override_limited_to_listed_models():
    """point_override.models: only the listed models are repointed (mean_tail for the 0.1-0.9
    grids), the others keep their cached mean (configs/tourism_mean_tail.yaml)."""
    from tsfm_hier.experiment import prepare_base
    from tsfm_hier.forecasters import BaseForecast, point_from_quantiles

    lv = np.arange(1, 10) / 10
    q = np.sort(np.random.default_rng(0).exponential(size=(3, 9, 4)), axis=1)
    base = BaseForecast(point_from_quantiles(q, lv, "mean"), np.zeros((3, 5)), q, lv)
    cfg = {"point_override": {"from": "mean", "to": "mean_tail", "models": ["a"]}}
    np.testing.assert_allclose(
        prepare_base(base, "backtest", cfg, "a").mean, point_from_quantiles(q, lv, "mean_tail")
    )
    assert prepare_base(base, "backtest", cfg, "b").mean is base.mean
    del cfg["point_override"]["models"]
    np.testing.assert_allclose(
        prepare_base(base, "backtest", cfg, "b").mean, point_from_quantiles(q, lv, "mean_tail")
    )


def test_tourism_mean_configs_use_registered_models():
    import yaml

    from tsfm_hier.forecasters import FORECASTERS

    for name in ("tourism_mean", "tourism_mean_tail"):
        cfg = yaml.safe_load(open(f"configs/{name}.yaml", encoding="utf-8"))
        assert all(m in FORECASTERS for m in cfg["models"])
        for a, b in cfg["significance"]["pairs"]:
            assert a.split("/")[0] in cfg["models"] and b.split("/")[0] in cfg["models"]
    tail = yaml.safe_load(open("configs/tourism_mean_tail.yaml", encoding="utf-8"))
    assert set(tail["point_override"]["models"]) <= set(tail["models"])

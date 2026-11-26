"""Tools for large and intermittent hierarchies (M5): structure, scales, low-rank MinT."""

import numpy as np
import pytest

from tsfm_hier import experiment, m5
from tsfm_hier.coherence import incoherence
from tsfm_hier.forecasters import BaseForecast, series_groups
from tsfm_hier.metrics import scales
from tsfm_hier.reconciliation import (
    LOWRANK_METHODS,
    METHODS,
    shrinkage_covariance,
    shrinkage_lowrank,
)


def fake_meta():
    """2 states, 3 stores, 2 categories, 3 departments, 4 items: 12 bottom series."""
    items = [
        ("FOODS", "FOODS_1", "FOODS_1_001"),
        ("FOODS", "FOODS_1", "FOODS_1_002"),
        ("FOODS", "FOODS_2", "FOODS_2_001"),
        ("HOBBIES", "HOBBIES_1", "HOBBIES_1_001"),
    ]
    stores = [("CA", "CA_1"), ("CA", "CA_2"), ("TX", "TX_1")]
    rows = [(st, so, c, d, i) for st, so in stores for c, d, i in items]
    return {k: np.array(col) for k, col in zip(m5.KEYS, zip(*rows))}


def grouped_S():
    ids, S, tags = m5._structure(fake_meta())
    return ids, S.astype(float), tags


def test_m5_structure_has_the_12_levels_and_is_coherent():
    ids, S, tags = grouped_S()
    assert list(tags) == [name for name, _ in m5.LEVELS]
    sizes = {k: len(v) for k, v in tags.items()}
    assert sizes == {
        "Total": 1,
        "State": 2,
        "Store": 3,
        "Category": 2,
        "Department": 3,
        "State/Category": 4,
        "State/Department": 6,
        "Store/Category": 6,
        "Store/Department": 9,
        "Item": 4,
        "State/Item": 8,
        "Store/Item": 12,
    }
    assert S.shape == (len(ids), 12) and np.array_equal(S[-12:], np.eye(12))
    pos = {u: i for i, u in enumerate(ids)}
    assert S[pos["Total"]].sum() == 12
    assert S[pos["CA/FOODS_1_001"]].sum() == 2  # two stores in CA
    for members in tags.values():  # every level partitions the bottom series
        assert np.array_equal(S[[pos[u] for u in members]].sum(axis=0), np.ones(12))
    # the item groups of the grouped in-context forecasters
    groups = series_groups(len(ids), ids, m5.ITEM_REGEX)
    assert len(groups) == 4 + 1
    assert all(len(g) == 1 + 2 + 3 for g in groups[:4])  # Item, 2 states, 3 stores
    item = [ids[i] for i in groups[0]]
    assert all("FOODS_1_001" in u for u in item)
    assert sorted(np.concatenate(groups)) == list(range(len(ids)))


def test_series_groups_default_is_one_group():
    (g,) = series_groups(5, None, None)
    assert list(g) == [0, 1, 2, 3, 4]


def test_scales_trim_leading_zeros():
    y = np.array([[0, 0, 0, 2.0, 4, 2, 4], [1.0, 2, 1, 2, 1, 2, 1], [0, 0, 0, 0, 0, 0, 0]])
    s1, _ = scales(y, 1)
    assert s1[0] == pytest.approx(8 / 6) and s1[1] == pytest.approx(1.0) and np.isnan(s1[2])
    t1, t2 = scales(y, 1, trim_leading_zeros=True)
    assert t1[0] == pytest.approx(2.0) and t2[0] == pytest.approx(4.0)  # from the first 2
    assert t1[1] == s1[1] and np.isnan(t1[2])


def _problem(T, seed=0):
    _, S, _ = grouped_S()
    rng = np.random.default_rng(seed)
    n = S.shape[0]
    y_hat = rng.normal(10, 3, size=(n, 7))
    resid = rng.normal(0, 1, size=(n, T)) * rng.uniform(0.3, 3, size=(n, 1))
    return S, y_hat, resid


@pytest.mark.parametrize("T", [10, 80])
@pytest.mark.parametrize("name", ["ols", "wls_struct", "wls_var", "mint_shrink"])
def test_lowrank_equals_dense(name, T):
    S, y_hat, resid = _problem(T)
    args = (S, y_hat, resid) if name in {"wls_var", "mint_shrink"} else (S, y_hat)
    dense, low = METHODS[name](*args), LOWRANK_METHODS[name](*args)
    assert np.allclose(low, dense, atol=1e-9)
    assert np.allclose(incoherence(S, low), 0, atol=1e-9)


@pytest.mark.parametrize("T", [10, 80])
def test_shrinkage_lowrank_rebuilds_the_dense_covariance(T):
    _, _, resid = _problem(T, seed=3)
    d, U, lam = shrinkage_lowrank(resid)
    assert 0 <= lam <= 1
    assert np.allclose(np.diag(d) + U @ U.T, shrinkage_covariance(resid), atol=1e-10)


def test_lowrank_survives_intermittent_series():
    """Series with all-zero residuals (no sales, forecast zero) make W singular."""
    S, y_hat, resid = _problem(30)
    resid[-3:] = 0.0  # three bottom series never sell
    resid[-4] = 1.0  # one with a constant residual
    for name in ("wls_var", "mint_shrink"):
        y = LOWRANK_METHODS[name](S, y_hat, resid)
        assert np.isfinite(y).all()
        assert np.allclose(incoherence(S, y), 0, atol=1e-6)
        # a zero-variance series is (all but) left unchanged
        assert np.allclose(y[-3:], y_hat[-3:], atol=1e-4)


def test_reconcile_lowrank_engine_and_clip0():
    S, y_hat, resid = _problem(40)
    base = BaseForecast(y_hat - 10, resid)  # many negative values
    a = experiment.reconcile("mint_shrink", S, base, engine="lowrank")
    b = experiment.reconcile("mint_shrink", S, base)
    assert np.allclose(a, b, atol=1e-9)
    c = experiment.reconcile("mint_shrink+clip0", S, base, engine="lowrank")
    assert (c >= 0).all() and np.allclose(c, np.clip(a, 0, None))


def test_level_weights_and_wrmsse():
    ids, S, tags = grouped_S()
    rng = np.random.default_rng(1)
    dollars = S @ rng.gamma(2, 3, size=(12, 60))
    w = experiment.level_weights(dollars, 50, ids, tags)
    pos = {u: i for i, u in enumerate(ids)}
    for members in tags.values():
        assert w[[pos[u] for u in members]].sum() == pytest.approx(1.0)
    assert w[pos["Total"]] == 1.0
    y_train = S @ rng.poisson(3, size=(12, 50)).astype(float)
    y_test = S @ rng.poisson(3, size=(12, 7)).astype(float)
    res = experiment.evaluate(y_test * 0.9, y_test, y_train, 1, ids, tags, True, w)
    by = res.set_index("level")
    assert by.loc["Total", "wrmsse"] == pytest.approx(by.loc["Total", "rmsse"])
    assert by.loc["Overall", "wrmsse"] == pytest.approx(by["wrmsse"].iloc[:-1].mean())


def test_series_groups_random_partition():
    groups = series_groups(10, None, None, group_size=4, group_seed=1)
    assert [len(g) for g in groups] == [4, 3, 3]
    assert sorted(np.concatenate(groups).tolist()) == list(range(10))
    again = series_groups(10, None, None, group_size=4, group_seed=1)
    assert all((a == b).all() for a, b in zip(groups, again))


def test_series_groups_cap_size_of_regex_groups():
    ids = ["Total", "A1", "A2", "A3", "A4", "B1"]
    groups = series_groups(6, ids, "^[AB]", group_size=2)
    assert [g.tolist() for g in groups] == [[1, 2], [3, 4], [5], [0]]


# ----------------------------------------------------------------------------- point forecasts
def test_point_from_quantiles_mean_and_median():
    from scipy import stats

    from tsfm_hier.forecasters import point_from_quantiles

    levels = np.array([0.01, 0.05, *np.arange(1, 10) / 10, 0.95, 0.99])
    # exponential law (right-skewed, like sales): mean 1, median log 2
    q = stats.expon.ppf(levels)[None, :, None].repeat(2, axis=2)
    assert np.allclose(point_from_quantiles(q, levels, "median"), np.log(2))
    mean = point_from_quantiles(q, levels, "mean")
    assert mean[0, 0] == pytest.approx(1.0, abs=0.02)  # vs the median 0.69
    # symmetric law: mean = median
    qn = stats.norm.ppf(levels, loc=3)[None, :, None]
    assert np.allclose(point_from_quantiles(qn, levels, "mean"), 3, atol=1e-9)
    # median between grid points
    lv = np.array([0.4, 0.6])
    assert np.allclose(point_from_quantiles(np.array([[[1.0], [3.0]]]), lv, "median"), 2.0)
    # intermittent item: 70 % zeros -> median 0, mean > 0, and sums add up
    lv9 = np.arange(1, 10) / 10
    q9 = np.where(lv9 < 0.7, 0.0, 1.0)[None, :, None]
    assert point_from_quantiles(q9, lv9, "median")[0, 0] == 0
    assert point_from_quantiles(q9, lv9, "mean")[0, 0] > 0.25


def test_cache_name_includes_kwargs_unless_legacy():
    cfg = {"horizon": 28, "residuals": {"n_resid": 28}, "model_kwargs": {"m": {"group_by": "x"}}}
    a = experiment.cache_name(cfg, "m", 100)
    assert a.startswith("m_h28_cut100_auto28_k") and a.endswith(".npz")
    assert experiment.cache_name(cfg, "other", 100) == "other_h28_cut100_auto28.npz"
    cfg2 = {**cfg, "model_kwargs": {"m": {"group_by": "y"}}}
    assert experiment.cache_name(cfg2, "m", 100) != a
    legacy = {**cfg, "cache_kwargs_in_key": False}
    assert experiment.cache_name(legacy, "m", 100) == "m_h28_cut100_auto28.npz"


def test_cache_roundtrip_keeps_quantiles_and_fitted_window(tmp_path):
    rng = np.random.default_rng(0)
    q = np.sort(rng.normal(size=(5, 3, 4)), axis=1)
    base = BaseForecast(
        q[:, 1], rng.normal(size=(5, 9)), q, np.array([0.1, 0.5, 0.9]), rng.normal(size=(5, 3, 9))
    )
    f = tmp_path / "x.npz"
    experiment.save_base(f, base, "backtest", 1.5)
    b, used, secs = experiment.load_base(f)
    assert used == "backtest" and secs == 1.5
    assert np.allclose(b.quantiles, q, rtol=1e-6)
    assert np.allclose(b.resid_quantiles, base.resid_quantiles, rtol=1e-6)
    cfg = {"residuals": {"fitted_window": 4}}
    assert experiment.prepare_base(b, "backtest", cfg).resid.shape == (5, 9)
    assert experiment.prepare_base(b, "fitted", cfg).resid.shape == (5, 4)
    old = tmp_path / "old.npz"  # cache written before quantiles were kept
    np.savez(old, mean=base.mean, resid=base.resid, resid_source="fitted", seconds=2.0)
    assert experiment.load_base(old)[0].quantiles is None


def test_wrmsse_pairwise_matches_evaluate():
    from tsfm_hier.significance import pairwise

    ids, S, tags = grouped_S()
    rng = np.random.default_rng(2)
    O, h = 3, 7
    y_train = S @ rng.poisson(3, size=(12, 50)).astype(float)
    w = experiment.level_weights(S @ rng.gamma(2, 3, size=(12, 60)), 50, ids, tags)
    W = np.tile(w, (O, 1))
    s1, s2 = scales(y_train, 1, True)
    losses, wr = {}, {}
    for name, f in (("a", 0.9), ("b", 1.2)):
        a = np.empty((O, len(ids), h))
        qq = np.empty_like(a)
        tot = []
        for o in range(O):
            y_test = S @ rng.poisson(3, size=(12, h)).astype(float)
            err = y_test - f * y_test
            a[o], qq[o] = np.abs(err) / s1[:, None], err**2 / s2[:, None]
            res = experiment.evaluate(f * y_test, y_test, y_train, 1, ids, tags, True, w)
            tot.append(res.set_index("level").loc["Overall", "wrmsse"])
        losses[(name, "none")] = (a, qq)
        wr[name] = np.mean(tot)
    pw = pairwise(losses, [(("a", "none"), ("b", "none"))], ids, tags, h, 50, 0, W)
    row = pw[(pw.metric == "wrmsse") & (pw.level == "Overall")].iloc[0]
    assert row.metric_a == pytest.approx(wr["a"]) and row.metric_b == pytest.approx(wr["b"])
    assert np.isfinite(row.dmb_p) and np.isnan(row.dm_p)

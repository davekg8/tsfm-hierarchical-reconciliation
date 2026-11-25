"""Paired significance tests: size under the null, power under an alternative, Holm."""

import numpy as np

from tsfm_hier.significance import (
    bootstrap_ratio,
    dm_blocks_test,
    dm_test,
    holm,
    nemenyi_mcb,
    wilcoxon_test,
)


def test_holm_matches_definition():
    p = np.array([0.01, 0.04, 0.03, np.nan, 0.005])
    adj = holm(p)
    # sorted: 0.005*4, 0.01*3, 0.03*2, 0.04*1 -> 0.02, 0.03, 0.06, 0.06 (monotone)
    assert np.allclose(adj[[4, 0, 2, 1]], [0.02, 0.03, 0.06, 0.06])
    assert np.isnan(adj[3])


def block_null(rng, n_blocks=4, h=12):
    """Loss differential with mean 0, correlated inside each origin, independent across."""
    return np.concatenate(
        [rng.normal() + 0.3 * np.cumsum(rng.normal(size=h)) for _ in range(n_blocks)]
    )


def test_dm_size_and_power():
    rng = np.random.default_rng(0)
    h, T = 12, 48
    hac = blocks = 0
    for _ in range(1000):
        d = block_null(rng)
        hac += dm_test(d, h)["dm_p"] < 0.05
        blocks += dm_blocks_test(d, 4)["dmb_p"] < 0.05
    assert blocks / 1000 < 0.08  # batch means keep the nominal 5 %
    assert hac / 1000 > 0.10  # HAC with 48 points over-rejects: the reason for dm_blocks_test
    d = rng.normal(loc=1.0, size=T)
    assert dm_test(d, h)["dm_p"] < 0.01


def test_wilcoxon_and_bootstrap_detect_shift():
    rng = np.random.default_rng(1)
    b = rng.gamma(2, 0.5, size=(4, 300))
    a = b * 0.9 + rng.normal(0, 0.01, size=b.shape).clip(-0.05, 0.05)
    w = wilcoxon_test(a.mean(0), b.mean(0))
    assert w["wilcoxon_p"] < 1e-6 and w["share_a_better"] > 0.9
    bs = bootstrap_ratio(a, b, n_boot=300)
    assert bs["boot_hi"] < 1 and abs(bs["ratio"] - 0.9) < 0.01
    same = bootstrap_ratio(b, b, n_boot=50)
    assert same["ratio"] == 1


def test_nemenyi_mcb_ranks():
    rng = np.random.default_rng(2)
    X = rng.normal(size=(200, 3)) + np.array([0.0, 0.0, 2.0])
    t, info = nemenyi_mcb(X, ["a", "b", "c"])
    assert info["friedman_p"] < 1e-10
    assert t.iloc[-1]["method"] == "c" and not t.iloc[-1]["as_good_as_best"]
    assert t.set_index("method").loc[["a", "b"], "as_good_as_best"].all()

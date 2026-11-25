import numpy as np
import pytest

from tsfm_hier.coherence import incoherence
from tsfm_hier.reconciliation import METHODS, TD_METHODS, nested_levels

# Total -> A, B ; A -> AA, AB ; B -> BA, BB
S = np.array(
    [
        [1, 1, 1, 1],
        [1, 1, 0, 0],
        [0, 0, 1, 1],
        [1, 0, 0, 0],
        [0, 1, 0, 0],
        [0, 0, 1, 0],
        [0, 0, 0, 1],
    ],
    dtype=float,
)


@pytest.mark.parametrize("name", list(METHODS))
def test_reconciled_forecasts_are_coherent(name):
    rng = np.random.default_rng(0)
    y_hat = rng.normal(10, 3, size=(7, 4))
    resid = rng.normal(0, 1, size=(7, 50))
    fn = METHODS[name]
    args = (S, y_hat, resid) if name in {"wls_var", "mint_shrink"} else (S, y_hat)
    y_tilde = fn(*args)
    assert np.allclose(incoherence(S, y_tilde), 0, atol=1e-8)


def test_coherent_input_is_unchanged():
    bottom = np.arange(8, dtype=float).reshape(4, 2)
    y = S @ bottom
    assert np.allclose(METHODS["ols"](S, y), y)


# ----------------------------------------------------------------------------- top-down
CHAIN = [np.array([0]), np.array([1, 2]), np.arange(3, 7)]


def _td_args(name, rng):
    y_train = S @ rng.gamma(5, 2, size=(4, 40))
    return y_train if name != "td_fcst_prop" else CHAIN


@pytest.mark.parametrize("name", list(TD_METHODS))
def test_top_down_is_coherent_and_keeps_the_total(name):
    rng = np.random.default_rng(0)
    y_hat = rng.normal(10, 3, size=(7, 4))
    y_tilde = TD_METHODS[name](S, y_hat, _td_args(name, rng))
    assert np.allclose(incoherence(S, y_tilde), 0, atol=1e-8)
    assert np.allclose(y_tilde[0], y_hat[0])


def test_historical_proportions():
    # Bottom shares constant over time: both historical variants recover them exactly.
    shares = np.array([0.1, 0.2, 0.3, 0.4])
    total = np.linspace(50, 80, 30)
    y_train = S @ (shares[:, None] * total[None, :])
    y_hat = np.full((7, 3), 100.0)
    for name in ("td_avg_prop", "td_prop_avg"):
        assert np.allclose(TD_METHODS[name](S, y_hat, y_train)[-4:], 100 * shares[:, None])


def test_forecast_proportions_keep_coherent_positive_input():
    bottom = np.random.default_rng(3).gamma(4, 2, size=(4, 5))
    y = S @ bottom
    assert np.allclose(TD_METHODS["td_fcst_prop"](S, y, CHAIN), y)


def test_forecast_proportions_negative_and_zero_forecasts():
    y_hat = np.array([[10.0], [-1.0], [2.0], [3.0], [1.0], [0.0], [0.0]])
    y = TD_METHODS["td_fcst_prop"](S, y_hat, CHAIN)
    # A's negative forecast counts as 0, so B gets the whole total; B's children, both
    # forecast at 0, split it equally.
    assert np.allclose(y[:, 0], [10, 0, 10, 0, 0, 5, 5])


def test_nested_levels_picks_a_tree_in_a_grouped_structure():
    # 2 regions x 2 purposes: Total, regions R1 R2, purposes P1 P2, bottom R1P1 R1P2 R2P1 R2P2
    G = np.array(
        [[1, 1, 1, 1], [1, 1, 0, 0], [0, 0, 1, 1], [1, 0, 1, 0], [0, 1, 0, 1], *np.eye(4)],
        dtype=float,
    )
    by_region = nested_levels(G, [np.array([0]), np.array([1, 2]), np.array([3, 4])])
    assert [c.tolist() for c in by_region] == [[0], [1, 2], [5, 6, 7, 8]]
    by_purpose = nested_levels(G, [np.array([3, 4]), np.array([1, 2])])
    assert [c.tolist() for c in by_purpose] == [[0], [3, 4], [5, 6, 7, 8]]
    y_hat = np.random.default_rng(0).gamma(4, 2, size=(9, 3))
    for chain in (by_region, by_purpose):
        assert np.allclose(incoherence(G, TD_METHODS["td_fcst_prop"](G, y_hat, chain)), 0)

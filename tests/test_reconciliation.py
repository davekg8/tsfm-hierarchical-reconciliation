import numpy as np
import pytest

from tsfm_hier.coherence import incoherence
from tsfm_hier.reconciliation import METHODS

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

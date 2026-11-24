"""Cross-check our numpy reconciliation against Nixtla's hierarchicalforecast."""

import numpy as np
import pytest

hf = pytest.importorskip("hierarchicalforecast.methods")

from tsfm_hier.reconciliation import METHODS  # noqa: E402

from test_reconciliation import S  # noqa: E402

CASES = {
    "bu": lambda: hf.BottomUp(),
    "ols": lambda: hf.MinTrace(method="ols"),
    "wls_struct": lambda: hf.MinTrace(method="wls_struct"),
    "wls_var": lambda: hf.MinTrace(method="wls_var"),
    "mint_shrink": lambda: hf.MinTrace(method="mint_shrink"),
}


@pytest.mark.parametrize("name", list(CASES))
def test_matches_hierarchicalforecast(name):
    rng = np.random.default_rng(1)
    T = 60
    bottom = rng.gamma(5, 2, size=(4, T))
    y_insample = S @ bottom
    y_hat_insample = y_insample + rng.normal(0, 1.5, size=y_insample.shape)
    y_hat = rng.normal(40, 5, size=(7, 6))

    ref = CASES[name]().fit_predict(
        S=S, y_hat=y_hat, y_insample=y_insample, y_hat_insample=y_hat_insample,
        tags={"bottom": np.arange(3, 7)},
    )["mean"]
    resid = y_insample - y_hat_insample
    fn = METHODS[name]
    if name == "mint_shrink":
        # hierarchicalforecast centres the residuals; the MinT paper / R `hts` do not.
        ours = fn(S, y_hat, resid, centred=True)
    elif name == "wls_var":
        ours = fn(S, y_hat, resid)
    else:
        ours = fn(S, y_hat)
    np.testing.assert_allclose(ours, ref, rtol=1e-5, atol=1e-6)

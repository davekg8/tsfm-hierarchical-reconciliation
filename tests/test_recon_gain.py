import numpy as np
import pandas as pd

from tsfm_hier.recon_gain import gain_table, origin_tests


def _acc():
    rng = np.random.default_rng(0)
    rows = []
    for o in range(12):
        noise = 1 + 0.01 * rng.standard_normal()
        for model, gain in (("ets", -0.01), ("fm", 0.03)):
            base = 0.8 * noise
            for method, v in (("none", base), ("mint_shrink", base * (1 + gain))):
                rows.append(
                    {
                        "model": model,
                        "method": method,
                        "origin": o,
                        "level": "Overall",
                        "mase": v,
                        "rmsse": v,
                    }
                )
    return pd.DataFrame(rows)


def test_gain_table_recovers_gain():
    t = gain_table(_acc(), ["ets", "fm"], ["mint_shrink"])
    g = t[(t.method == "mint_shrink") & (t.metric == "mase")].set_index("model")["gain"]
    assert np.isclose(g["ets"], -0.01) and np.isclose(g["fm"], 0.03)


def test_origin_tests_difference_of_gains():
    t = origin_tests(_acc(), ["ets", "fm"], ["mint_shrink"], ref="ets", n_boot=200)
    d = t[(t.kind == "diff") & (t.metric == "mase")].iloc[0]
    assert d.model == "fm" and np.isclose(d.estimate, 0.04)
    assert d.share_neg == 0.0
    assert set(t.kind) == {"gain", "diff"}

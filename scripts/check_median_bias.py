"""Médiane ou moyenne ? Vérifie le biais des prévisions ponctuelles de Chronos-Bolt.

Chronos renvoie la médiane prédictive. Sur des séries asymétriques à droite, la somme des
médianes du bas sous-estime le total, ce qui crée de l'incohérence et pèse sur la
réconciliation. Ce script refait Chronos-Bolt small (CPU suffit, ~2 min) sur les 4 origines
de `tourism_chronos_rolling.yaml`, avec deux prévisions ponctuelles :

- la médiane (q0.5), comme le pipeline actuel ;
- la moyenne des quantiles 0.1..0.9, approximation de la moyenne prédictive ;

puis réconcilie chacune (BU, WLS-var, MinT) avec des résidus de backtesting à un pas (36).

    python scripts/check_median_bias.py --out docs/results/tourism_large/data/mean_vs_median.csv
"""

from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

from tsfm_hier.data import load
from tsfm_hier.experiment import evaluate, to_panel
from tsfm_hier.reconciliation import METHODS

QUANTILES = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]


def main() -> None:
    import torch
    from chronos import BaseChronosPipeline

    p = argparse.ArgumentParser()
    p.add_argument("--data-dir", default="data")
    p.add_argument("--out", default="mean_vs_median.csv")
    p.add_argument("--n-origins", type=int, default=4)
    p.add_argument("--n-resid", type=int, default=36)
    args = p.parse_args()

    Y_df, S_df, tags = load("TourismLarge", args.data_dir)
    ids = list(S_df.index)
    S = S_df.to_numpy(float)
    Y, _ = to_panel(Y_df, ids)
    h = season = 12
    pipe = BaseChronosPipeline.from_pretrained(
        "amazon/chronos-bolt-small", device_map="cpu", torch_dtype=torch.float32
    )

    def forecast(Ytr: np.ndarray, horizon: int) -> tuple[np.ndarray, np.ndarray]:
        q, _ = pipe.predict_quantiles(
            [torch.tensor(y, dtype=torch.float32) for y in Ytr],
            prediction_length=horizon,
            quantile_levels=QUANTILES,
        )
        q = q.numpy()
        return q[..., QUANTILES.index(0.5)], q.mean(-1)

    rows = []
    for k in range(args.n_origins):
        cut = Y.shape[1] - h - 12 * k
        y_train, y_test = Y[:, :cut], Y[:, cut : cut + h]
        med, mean = forecast(y_train, h)
        p_med = np.empty((len(ids), args.n_resid))
        p_mean = np.empty_like(p_med)
        for j, t in enumerate(range(cut - args.n_resid, cut)):
            a, b = forecast(Y[:, :t], 1)
            p_med[:, j], p_mean[:, j] = a[:, 0], b[:, 0]
        for point, f, preds in [("médiane", med, p_med), ("moyenne", mean, p_mean)]:
            resid = y_train[:, -args.n_resid :] - preds
            for method in ["none", "bu", "wls_var", "mint_shrink"]:
                if method == "none":
                    y_pred = f
                elif method in ("wls_var", "mint_shrink"):
                    y_pred = METHODS[method](S, f, resid)
                else:
                    y_pred = METHODS[method](S, f)
                res = evaluate(y_pred, y_test, y_train, season, ids, tags)
                res["origin"], res["point"], res["method"] = k, point, method
                rows.append(res)
        print(f"origine {k} terminée", flush=True)
    pd.concat(rows).to_csv(args.out, index=False)


if __name__ == "__main__":
    main()

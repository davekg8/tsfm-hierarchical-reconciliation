"""Paired tests that respect the dependence between series, from the forecast cache.

    python scripts/dependence_tests.py --config configs/tourism_tsfm_zoo.yaml
    python scripts/dependence_tests.py --config configs/m5_mean_tail.yaml

Uses the ``dependence`` block of the config (pairs, models and methods of the MCB, levels,
number of replicates). Only the cache files of the models named there are needed.

Writes to <out-dir>/<dataset>/dependence/:
  bootstrap.csv    pair x metric x level x scheme (iid / subtree / crossed): relative
                   difference, 95 % interval, p-value, Holm-adjusted p-value
                   (see tsfm_hier/dependence.py)
  mcb_bottom.csv   Friedman / Nemenyi / MCB with the bottom series only as units
  mcb_origins.csv  the same with the forecast origins as units (level metric per origin)
  friedman.csv     Friedman statistic, p-value and critical difference of both
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from tsfm_hier.data import label
from tsfm_hier.dependence import compare, series_factors
from tsfm_hier.significance import load_losses, load_weights, nemenyi_mcb, series_metric


def key(s: str) -> tuple[str, str]:
    model, method = s.split("/")
    return model, method


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True)
    parser.add_argument("--data-dir", default="data")
    parser.add_argument("--out-dir", default="results")
    args = parser.parse_args()
    with open(args.config, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    dep = cfg["dependence"]
    pairs = [(key(a), key(b)) for a, b in dep["pairs"]]
    mcb_keys = [(m, meth) for meth in dep["mcb"]["methods"] for m in dep["mcb"]["models"]]
    needed = sorted({k for p in pairs for k in p} | set(mcb_keys))
    # One load per method, with only the models that need it: a model whose cache has no
    # residuals (NaN) can then be compared without MinT / WLS-var.
    losses = {}
    for meth in sorted({meth for _, meth in needed}):
        ms = sorted({m for m, x in needed if x == meth})
        part, ids, tags = load_losses({**cfg, "models": ms}, args.data_dir, args.out_dir, [meth])
        losses.update(part)
    cfg = {**cfg, "models": sorted({m for m, _ in needed})}
    weights = load_weights(cfg, args.data_dir)
    factors = series_factors(cfg["dataset"], ids)
    pos = {u: k for k, u in enumerate(ids)}
    bottom = list(tags)[-1]
    levels = {"Overall": list(range(len(ids)))}
    for lv in dep.get("levels", [bottom]):
        levels[lv] = [pos[u] for u in tags[lv]]

    metrics = dep.get("metrics", ["mase", "rmsse"])
    values = {}
    for k in needed:
        a, q = losses[k]
        for metric in metrics:
            if metric == "wrmsse":
                r = np.nan_to_num(series_metric(a, q, "rmsse"))
                values[(k, metric)] = weights * r / len(tags)
            else:
                values[(k, metric)] = series_metric(a, q, metric)
    # WRMSSE is a sum of per-level weighted RMSSE: within a level the contributions are summed,
    # so the ratio of sums over that level's series is the ratio of the level's WRMSSE.

    out = Path(args.out_dir) / label(cfg) / "dependence"
    out.mkdir(parents=True, exist_ok=True)
    res = compare(pairs, values, levels, factors, n_boot=dep.get("n_boot", 5000), seed=cfg["seed"])
    res.to_csv(out / "bootstrap.csv", index=False)

    names = ["/".join(k) for k in mcb_keys]
    alpha = dep.get("alpha", 0.05)
    mcb_rows, infos = [], []
    for metric in metrics:
        if metric == "wrmsse":
            # per origin: WRMSSE of the whole hierarchy; no bottom-only version (weights of one
            # level only would be the RMSSE of that level, reported under rmsse).
            X = np.stack([values[(k, metric)].sum(axis=1) for k in mcb_keys], axis=1)
            units = {"origins": X}
        else:
            bidx = levels[bottom]
            Xb = np.stack([np.nanmean(values[(k, metric)][:, bidx], axis=0) for k in mcb_keys], 1)
            Xo = np.stack([np.nanmean(values[(k, metric)], axis=1) for k in mcb_keys], axis=1)
            units = {"bottom": Xb, "origins": Xo}
        for unit, X in units.items():
            t, info = nemenyi_mcb(X, names, alpha)
            t.insert(0, "units", unit)
            t.insert(0, "metric", metric)
            mcb_rows.append(t)
            infos.append({"metric": metric, "units": unit, **info})
    mcb = pd.concat(mcb_rows, ignore_index=True)
    mcb[mcb["units"] == "bottom"].to_csv(out / "mcb_bottom.csv", index=False)
    mcb[mcb["units"] == "origins"].to_csv(out / "mcb_origins.csv", index=False)
    pd.DataFrame(infos).to_csv(out / "friedman.csv", index=False)

    pd.set_option("display.width", 220, "display.max_columns", 30, "display.precision", 4)
    wide = res.pivot_table(
        index=["a", "b", "metric", "level", "rel_diff"], columns="scheme", values="p_holm"
    )
    print("=== p-values ajustées (Holm), par schéma de rééchantillonnage ===")
    print(wide[["iid", "subtree", "crossed"]].to_string())
    print("\n=== MCB ===")
    print(mcb.to_string(index=False))
    print(pd.DataFrame(infos).to_string(index=False))


if __name__ == "__main__":
    main()

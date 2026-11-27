"""Pourquoi MinT à rang faible déraille-t-il sur une fenêtre ? Diagnostic depuis le cache.

    python scripts/diagnose_mint.py --config configs/m5_mean.yaml \
        --cases moirai2_small_mean:5 timesfm3_univariate_mean:4 chronos2_in_context_grouped_mean:5 \
        --cache <dossier du cache M5_ipd20_s42> --out diag_mint

Pour chaque cas modèle:origine (origine 0 = dernière fenêtre), relit les prévisions de base et
les résidus en cache, puis :
  1. décrit les résidus : λ de shrinkage, séries à variance nulle, plus grands |résidus| (série,
     pas de backtest, valeur, rapport à l'écart-type de la série), part du 1er vecteur singulier ;
  2. réconcilie avec MinT, WLS-var et des variantes de MinT : sans le pas de backtest le plus
     extrême, résidus écrêtés (winsorisés à 5 écarts-types), λ forcé à 1 (= WLS-var), et avec
     la moyenne corrigée de la queue (mean_tail) ;
  3. mesure le RMSSE global et du Total, et les séries les plus corrigées par MinT.
Sorties : <out>/diag_mint.csv (une ligne par cas x variante), <out>/diag_mint.txt (résumé).
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from tsfm_hier.experiment import (
    cache_name,
    load_base,
    load_dataset,
    metric_scales,
    origins,
    prepare_base,
    repoint,
    to_panel,
)
from tsfm_hier.forecasters import BaseForecast
from tsfm_hier.reconciliation import project_lowrank, shrinkage_lowrank


def rmsse(err: np.ndarray, scale2: np.ndarray) -> np.ndarray:
    """RMSSE per series; scale2 = mean squared (seasonal) difference (`metrics.scales`)."""
    return np.sqrt((err**2).mean(axis=1) / scale2)


def variants(base: BaseForecast):
    r = base.resid
    yield "base (sans réconciliation)", None
    yield "WLS-var", ("diag", r)
    yield "MinT", ("mint", r)
    # sans le pas de backtest qui porte le plus grand |résidu| standardisé
    sd = np.sqrt((r**2).mean(axis=1, keepdims=True))
    z = np.abs(r) / np.where(sd > 0, sd, 1)
    t = int(np.unravel_index(np.nanargmax(z), z.shape)[1])
    yield f"MinT sans le pas {t}", ("mint", np.delete(r, t, axis=1))
    # winsorisation par série à 5 écarts-types robustes (MAD)
    med = np.median(r, axis=1, keepdims=True)
    mad = 1.4826 * np.median(np.abs(r - med), axis=1, keepdims=True)
    lim = 5 * np.where(mad > 0, mad, sd)
    yield "MinT résidus écrêtés", ("mint", np.clip(r, med - lim, med + lim))
    yield "MinT λ = 1", ("diag", r)


def reconcile(S, y_hat, how, resid):
    if how is None:
        return y_hat
    if how == "diag":
        return project_lowrank(S, y_hat, np.nanmean(resid**2, axis=1))
    d, U, _ = shrinkage_lowrank(resid)
    return project_lowrank(S, y_hat, d, U)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--config", required=True)
    p.add_argument("--cases", nargs="+", required=True, help="modele:origine")
    p.add_argument("--cache", required=True)
    p.add_argument("--data-dir", default="data")
    p.add_argument("--out", default="diag_mint")
    args = p.parse_args()
    cfg = yaml.safe_load(open(args.config, encoding="utf-8"))
    Y_df, S_df, tags = load_dataset(cfg, args.data_dir)
    ids = list(S_df.index)
    S = S_df.to_numpy(dtype=float)
    Y, dates = to_panel(Y_df, ids)
    h = cfg["horizon"]
    cutoffs = origins(Y.shape[1], h, cfg.get("n_origins", 1), cfg.get("origin_step"))
    tot = ids.index("Total") if "Total" in ids else 0
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    rows, lines = [], []
    for case in args.cases:
        model, k = case.split(":")
        k = int(k)
        cutoff = cutoffs[k]
        base, used, _ = load_base(Path(args.cache) / cache_name(cfg, model, cutoff))
        base = prepare_base(base, used, cfg, model)
        y_train, y_test = Y[:, :cutoff], Y[:, cutoff : cutoff + h]
        _, rscale = metric_scales(y_train, cfg)
        r = base.resid
        d, U, lam = shrinkage_lowrank(r)
        var = (r**2).mean(axis=1)
        sd = np.sqrt(var)
        z = np.abs(r) / np.where(sd > 0, sd, 1)[:, None]
        top = np.argsort(np.abs(r), axis=None)[::-1][:5]
        sv = np.linalg.svd(r / np.where(sd > 0, sd, 1)[:, None], compute_uv=False)
        lines += [
            f"=== {model}, origine {k} (fenêtre du {dates[cutoff].date()}), résidus {used} {r.shape}",
            f"λ = {lam:.3f} ; séries à variance nulle : {(var == 0).sum()} ; "
            f"part du 1er vecteur singulier (résidus réduits) : {sv[0]**2 / (sv**2).sum():.1%}",
            f"|z| max = {np.nanmax(z):.1f} ; résidus > 10 écarts-types : {(z > 10).sum()}",
            "5 plus grands |résidus| : "
            + "; ".join(
                f"{ids[i]} pas {t} : {r[i, t]:.1f} (z {z[i, t]:.1f})"
                for i, t in (np.unravel_index(j, r.shape) for j in top)
            ),
            f"prévision de base : min {base.mean.min():.2f}, max {base.mean.max():.1f} ; "
            f"somme du bas / Total = {base.mean[len(ids) - S.shape[1]:].sum() / base.mean[tot].sum():.3f}",
        ]
        cases = [(base, "")]
        # point_override already applied mean_tail: repointing again would shift the
        # residuals a second time (the "+ mean_tail" rows of the first m5_mean_tail run).
        po = cfg.get("point_override")
        repointed = bool(po) and (po.get("models") is None or model in po["models"])
        if base.quantiles is not None and not repointed:
            cases.append((repoint(base, "mean_tail"), " + mean_tail"))
        for b, suffix in cases:
            for name, spec in variants(b):
                how, rr = (None, None) if spec is None else spec
                yp = reconcile(S, b.mean, how, rr)
                e = rmsse(y_test - yp, rscale)
                corr = np.abs(yp - b.mean).mean(axis=1)
                worst = int(np.argmax(corr))
                rows.append(
                    {
                        "model": model,
                        "origin": k,
                        "variant": name + suffix,
                        "rmsse_all": float(np.nanmean(e)),
                        "rmsse_total": float(e[tot]),
                        "mean_abs_correction": float(corr.mean()),
                        "most_corrected": ids[worst],
                        "most_corrected_by": float(corr[worst]),
                    }
                )
        lines.append("")
    df = pd.DataFrame(rows)
    df.to_csv(out / "diag_mint.csv", index=False)
    txt = "\n".join(lines) + "\n" + df.round(3).to_string(index=False)
    (out / "diag_mint.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()

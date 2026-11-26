"""Figures épurées (format téléphone) du gain d'une méthode de réconciliation par modèle.

    python scripts/plot_reconciliation_gain.py \
        --table docs/results/tourism_large/data/recon_gain/gain_table.csv \
        --by-origin docs/results/tourism_large/data/recon_gain/gain_by_origin.csv \
        --out docs/results/tourism_large/figures --prefix fig12_gain_mint

Une image par métrique : une barre par modèle, gain relatif (%) de --method sur les
prévisions de base (moyenne), un point par origine si --by-origin est donné ; la référence
(ETS) en gris, les modèles de fondation en bleu. Titre descriptif, sans interprétation.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

NAMES = {
    "ets_clip": "ETS",
    "ets": "ETS",
    "chronos2_in_context_clip": "Chronos-2 in-context",
    "chronos2_in_context": "Chronos-2 in-context",
    "chronos2_univariate_clip": "Chronos-2",
    "timesfm3_in_context_clip": "TimesFM 3 in-context",
    "timesfm3_univariate_clip": "TimesFM 3",
    "timesfm25_clip": "TimesFM 2.5",
    "moirai2_small_clip": "Moirai 2",
}
DEFAULT_MODELS = [
    "ets_clip",
    "chronos2_in_context_clip",
    "timesfm3_in_context_clip",
    "timesfm3_univariate_clip",
    "timesfm25_clip",
    "moirai2_small_clip",
]
METRIC_NAMES = {"rmsse": "RMSSE", "mase": "MASE", "wrmsse": "WRMSSE"}
METHOD_NAMES = {
    "mint_shrink": "MinT",
    "bu": "Bottom-Up",
    "wls_struct": "WLS-struct",
    "wls_var": "WLS-var",
    "ols": "OLS",
    "td_fcst_prop": "Top-Down",
}
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
REF, TSFM = "#8c8c8c", "#257de0"


def plot(g, by_origin, models, ref, metric, method, path, note):
    """Titre descriptif (ce qui est tracé), sans interprétation."""
    g = g.set_index("model").reindex(models).dropna(subset=["gain"])
    vals = 100 * g["gain"]
    labels = [NAMES.get(m, m) for m in g.index]
    fig, ax = plt.subplots(figsize=(5.4, 6.75), dpi=200)  # 1080 x 1350 px
    y = list(range(len(vals)))[::-1]
    colors = [REF if m == ref else TSFM for m in g.index]
    ax.barh(y, vals, color=colors, height=0.6, alpha=0.9, zorder=2)
    pts = []
    if by_origin is not None:
        for yi, m in zip(y, g.index):
            v = 100 * by_origin.loc[by_origin["model"] == m, "gain"].to_numpy()
            ax.scatter(v, [yi] * len(v), s=14, color=INK, alpha=0.55, zorder=3, lw=0)
            pts.extend(v)
    allv = [*vals, *pts, 0]
    lo, hi = min(allv), max(allv)
    pad = 0.08 * (hi - lo)
    ax.set_xlim(lo - pad, hi + pad)
    for yi, v in zip(y, vals):
        ax.text(
            hi + pad,
            yi + 0.36,
            f"{v:+.1f} %".replace(".", ",").replace("-", "−"),
            va="center",
            ha="right",
            fontsize=11,
            color=INK,
            fontweight="bold",
        )
    ax.set_yticks(y, labels, fontsize=12, color=INK)
    ax.axvline(0, color=INK, lw=1, zorder=1)
    ax.grid(axis="x", color=GRID, lw=0.8, zorder=0)
    ax.xaxis.set_major_formatter(lambda x, _: f"{x:+.0f} %".replace("-", "−") if x else "0")
    ax.tick_params(axis="x", labelsize=10, colors=MUTED, length=0)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(axis="y", length=0)
    mname = METHOD_NAMES.get(method, method)
    fig.text(
        0.06,
        0.965,
        f"Gain de {mname} en {METRIC_NAMES.get(metric, metric)}, par modèle",
        fontsize=16,
        fontweight="bold",
        color=INK,
        ha="left",
        va="top",
    )
    sub = f"Variation de l'erreur après {mname}, par rapport aux prévisions de base"
    fig.text(0.06, 0.915, sub, fontsize=10.5, color=MUTED, ha="left", va="top")
    legend = "Barre et chiffre : moyenne des 12 années. Points : chaque année."
    if by_origin is None:
        legend = "Moyenne des années de test."
    fig.text(0.06, 0.885, legend, fontsize=10.5, color=MUTED, ha="left", va="top")
    fig.text(0.06, 0.025, note, fontsize=9.5, color=MUTED, ha="left")
    fig.subplots_adjust(left=0.36, right=0.96, top=0.84, bottom=0.08)
    fig.savefig(path, facecolor="white")
    plt.close(fig)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--table", required=True, help="gain_table.csv")
    p.add_argument("--out", required=True)
    p.add_argument("--prefix", default="gain_mint")
    p.add_argument("--method", default="mint_shrink")
    p.add_argument("--ref", default="ets_clip")
    p.add_argument("--models", nargs="*", default=DEFAULT_MODELS)
    p.add_argument("--by-origin", help="gain_by_origin.csv : ajoute un point par année")
    p.add_argument(
        "--note",
        default="Négatif = erreur plus faible. TourismLarge, 555 séries, tests 2005-2016.",
    )
    args = p.parse_args()
    t = pd.read_csv(args.table)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    bo = pd.read_csv(args.by_origin) if args.by_origin else None
    for metric, g in t[t["method"] == args.method].groupby("metric", sort=False):
        o = None if bo is None else bo[(bo["metric"] == metric) & (bo["method"] == args.method)]
        path = out / f"{args.prefix}_{metric}.png"
        plot(g, o, args.models, args.ref, metric, args.method, path, args.note)


if __name__ == "__main__":
    main()

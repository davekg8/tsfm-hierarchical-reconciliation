"""Figures épurées (format téléphone) du gain d'une méthode de réconciliation par modèle.

    python scripts/plot_reconciliation_gain.py \
        --table docs/results/tourism_large/data/recon_gain/gain_table.csv \
        --by-origin docs/results/tourism_large/data/recon_gain/gain_by_origin.csv \
        --out docs/results/tourism_large/figures --prefix fig12_gain_mint [--box]

Une image par métrique : une barre par modèle, gain relatif (%) de --method sur les
prévisions de base (moyenne), un point par origine si --by-origin est donné ; la référence
(ETS) en gris, les modèles de fondation en bleu. Titre descriptif, sans interprétation.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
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
REF, TSFM = "#c4c4c4", "#a9cdf5"  # barres claires : les points annuels restent lisibles
BETTER, WORSE = "#008a17", "#d03b3c"
YEAR_CMAP = "YlOrBr"  # une teinte, clair = ancien, foncé = récent


def plot(g, by_origin, models, ref, metric, method, path, note, last_year):
    """Titre descriptif (ce qui est tracé), sans interprétation."""
    import numpy as np
    from matplotlib import colormaps
    from matplotlib.colors import ListedColormap, Normalize

    g = g.set_index("model").reindex(models).dropna(subset=["gain"])
    vals = 100 * g["gain"]
    labels = [NAMES.get(m, m) for m in g.index]
    fig, ax = plt.subplots(figsize=(5.4, 6.75), dpi=200)  # 1080 x 1350 px
    y = list(range(len(vals)))[::-1]
    colors = [REF if m == ref else TSFM for m in g.index]
    ax.barh(y, vals, color=colors, height=0.62, zorder=2)
    pts, sc = [], None
    if by_origin is not None:
        years = last_year - by_origin["origin"]
        norm = Normalize(years.min(), years.max())
        cmap = ListedColormap(colormaps[YEAR_CMAP](np.linspace(0.3, 1.0, 256)))  # sans jaune pâle
        for yi, m in zip(y, g.index):
            sub = by_origin[by_origin["model"] == m]
            v = 100 * sub["gain"].to_numpy()
            sc = ax.scatter(
                v,
                [yi] * len(v),
                c=last_year - sub["origin"],
                cmap=cmap,
                norm=norm,
                s=34,
                edgecolors="white",
                linewidths=0.6,
                zorder=3,
            )
            pts.extend(v)
    allv = [*vals, *pts, 0]
    lo, hi = min(allv), max(allv)
    pad = 0.06 * (hi - lo)
    col = hi + 0.36 * (hi - lo)  # colonne des chiffres, à droite des points
    ax.set_xlim(lo - pad, col + 0.02 * (hi - lo))
    for yi, v in zip(y, vals):
        ax.text(
            col,
            yi,
            f"{v:+.1f} %".replace(".", ",").replace("-", "−"),
            va="center",
            ha="right",
            fontsize=13,
            color=INK,
            fontweight="bold",
        )
    ax.set_yticks(y, labels, fontsize=12, color=INK)
    ax.axvline(0, color=INK, lw=1, zorder=1)
    ax.set_xticks([t for t in ax.get_xticks() if lo - pad <= t <= hi + pad])
    ax.grid(axis="x", color=GRID, lw=0.8, zorder=0)
    ax.xaxis.set_major_formatter(lambda x, _: f"{x:+.0f} %".replace("-", "−") if x else "0")
    ax.tick_params(axis="x", labelsize=10, colors=MUTED, length=0)
    for s in ("top", "right", "left", "bottom"):
        ax.spines[s].set_visible(False)
    ax.tick_params(axis="y", length=0)
    # Sens de lecture, en couleur, sous l'axe (centré sur le graphique)
    tr = ax.transAxes
    ax.text(
        0.5,
        -0.085,
        "◀ erreur plus faible  ",
        transform=tr,
        ha="right",
        va="top",
        fontsize=11,
        color=BETTER,
        fontweight="bold",
    )
    ax.text(
        0.5,
        -0.085,
        "  erreur plus forte ▶",
        transform=tr,
        ha="left",
        va="top",
        fontsize=11,
        color=WORSE,
        fontweight="bold",
    )
    mname = METHOD_NAMES.get(method, method)
    fig.text(
        0.06,
        0.965,
        f"Impact de {mname} sur le {METRIC_NAMES.get(metric, metric)}, par modèle",
        fontsize=15.5,
        fontweight="bold",
        color=INK,
        ha="left",
        va="top",
    )
    sub = f"Variation de l'erreur après {mname}, par rapport aux prévisions de base"
    fig.text(0.06, 0.918, sub, fontsize=10.5, color=MUTED, ha="left", va="top")
    legend = "Barre et chiffre : moyenne des années. Points : chaque année."
    if by_origin is None:
        legend = "Moyenne des années de test."
    fig.text(0.06, 0.89, legend, fontsize=10.5, color=MUTED, ha="left", va="top")
    fig.subplots_adjust(left=0.36, right=0.96, top=0.77, bottom=0.17)
    if sc is not None:
        cax = fig.add_axes([0.36, 0.835, 0.45, 0.016])
        cb = fig.colorbar(sc, cax=cax, orientation="horizontal")
        y0, y1 = int(years.min()), int(years.max())
        ticks = sorted({y0, y0 + (y1 - y0) // 3, y0 + 2 * (y1 - y0) // 3, y1})
        cb.set_ticks(ticks, labels=[str(t) for t in ticks])
        cb.ax.tick_params(labelsize=9.5, colors=MUTED, length=0)
        cb.outline.set_visible(False)
        fig.text(0.34, 0.843, "Année de test", fontsize=9.5, color=MUTED, ha="right", va="center")
    fig.text(0.06, 0.025, note, fontsize=9.5, color=MUTED, ha="left")
    fig.savefig(path, facecolor="white")
    plt.close(fig)


def plot_box(g, by_origin, models, ref, metric, method, path, note):
    """Boxplot des gains annuels par modèle ; losange et chiffre = moyenne (gain_table)."""
    g = g.set_index("model").reindex(models).dropna(subset=["gain"])
    means = 100 * g["gain"]
    labels = [NAMES.get(m, m) for m in g.index]
    data = [100 * by_origin.loc[by_origin["model"] == m, "gain"].to_numpy() for m in g.index]
    fig, ax = plt.subplots(figsize=(5.4, 6.75), dpi=200)  # 1080 x 1350 px
    y = list(range(len(data)))[::-1]
    bp = ax.boxplot(
        data,
        positions=y,
        orientation="horizontal",
        widths=0.55,
        whis=(0, 100),
        patch_artist=True,
        showfliers=False,
        zorder=2,
        medianprops={"color": INK, "lw": 2},
        whiskerprops={"color": MUTED, "lw": 1.2},
        capprops={"color": MUTED, "lw": 1.2},
    )
    for patch, m in zip(bp["boxes"], g.index):
        patch.set(facecolor=REF if m == ref else TSFM, edgecolor=MUTED, lw=1)
    ax.scatter(means, y, marker="D", s=40, color="white", edgecolors=INK, linewidths=1.3, zorder=4)
    allv = [*np.concatenate(data), *means, 0]
    lo, hi = min(allv), max(allv)
    pad = 0.06 * (hi - lo)
    col = hi + 0.36 * (hi - lo)
    ax.set_xlim(lo - pad, col + 0.02 * (hi - lo))
    for yi, v in zip(y, means):
        ax.text(
            col,
            yi,
            f"{v:+.1f} %".replace(".", ",").replace("-", "−"),
            va="center",
            ha="right",
            fontsize=13,
            color=INK,
            fontweight="bold",
        )
    ax.set_yticks(y, labels, fontsize=12, color=INK)
    _axes_style(ax, lo, hi, pad)
    mname = METHOD_NAMES.get(method, method)
    _header(fig, mname, metric)
    fig.text(
        0.06,
        0.89,
        f"Boîte : les {len(data[0])} années de test (trait = médiane,",
        fontsize=10.5,
        color=MUTED,
        ha="left",
        va="top",
    )
    fig.text(
        0.06,
        0.862,
        "boîte = moitié centrale, moustaches = min et max).",
        fontsize=10.5,
        color=MUTED,
        ha="left",
        va="top",
    )
    fig.text(
        0.06,
        0.834,
        "◇ et chiffre : moyenne des années.",
        fontsize=10.5,
        color=MUTED,
        ha="left",
        va="top",
    )
    fig.subplots_adjust(left=0.36, right=0.96, top=0.79, bottom=0.17)
    fig.text(0.06, 0.025, note, fontsize=9.5, color=MUTED, ha="left")
    fig.savefig(path, facecolor="white")
    plt.close(fig)


def _axes_style(ax, lo, hi, pad):
    ax.axvline(0, color=INK, lw=1, zorder=1)
    ax.set_xticks([t for t in ax.get_xticks() if lo - pad <= t <= hi + pad])
    ax.grid(axis="x", color=GRID, lw=0.8, zorder=0)
    ax.xaxis.set_major_formatter(lambda x, _: f"{x:+.0f} %".replace("-", "−") if x else "0")
    ax.tick_params(axis="x", labelsize=10, colors=MUTED, length=0)
    for s in ("top", "right", "left", "bottom"):
        ax.spines[s].set_visible(False)
    ax.tick_params(axis="y", length=0)
    for x, txt, ha, color in (
        (0.5, "◀ erreur plus faible  ", "right", BETTER),
        (0.5, "  erreur plus forte ▶", "left", WORSE),
    ):
        ax.text(
            x,
            -0.085,
            txt,
            transform=ax.transAxes,
            ha=ha,
            va="top",
            fontsize=11,
            color=color,
            fontweight="bold",
        )


def _header(fig, mname, metric):
    fig.text(
        0.06,
        0.965,
        f"Impact de {mname} sur le {METRIC_NAMES.get(metric, metric)}, par modèle",
        fontsize=15.5,
        fontweight="bold",
        color=INK,
        ha="left",
        va="top",
    )
    sub = f"Variation de l'erreur après {mname}, par rapport aux prévisions de base"
    fig.text(0.06, 0.918, sub, fontsize=10.5, color=MUTED, ha="left", va="top")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--table", required=True, help="gain_table.csv")
    p.add_argument("--out", required=True)
    p.add_argument("--prefix", default="gain_mint")
    p.add_argument("--method", default="mint_shrink")
    p.add_argument("--ref", default="ets_clip")
    p.add_argument("--models", nargs="*", default=DEFAULT_MODELS)
    p.add_argument("--by-origin", help="gain_by_origin.csv : ajoute un point par année")
    p.add_argument("--box", action="store_true", help="boxplots des années (avec --by-origin)")
    p.add_argument("--last-year", type=int, default=2016, help="année de test de l'origine 0")
    p.add_argument(
        "--note",
        default="TourismLarge, 555 séries, 12 années de test (2005-2016).",
    )
    args = p.parse_args()
    t = pd.read_csv(args.table)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    bo = pd.read_csv(args.by_origin) if args.by_origin else None
    for metric, g in t[t["method"] == args.method].groupby("metric", sort=False):
        o = None if bo is None else bo[(bo["metric"] == metric) & (bo["method"] == args.method)]
        if args.box:
            path = out / f"{args.prefix}_box_{metric}.png"
            plot_box(g, o, args.models, args.ref, metric, args.method, path, args.note)
            continue
        path = out / f"{args.prefix}_{metric}.png"
        plot(g, o, args.models, args.ref, metric, args.method, path, args.note, args.last_year)


if __name__ == "__main__":
    main()

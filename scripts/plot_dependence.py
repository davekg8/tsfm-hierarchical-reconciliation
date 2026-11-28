"""Figures épurées (format téléphone) des intervalles à 95 % selon le rééchantillonnage.

    python scripts/plot_dependence.py --csv results/TourismLarge/dependence/bootstrap.csv \
        --out docs/results/tourism_large/figures/dependence --dataset tourism

``--dataset tourism_mean`` : TourismLarge en moyenne (configs/tourism_mean_tail.yaml), avec en
plus l'écart avec ETS quand MinT est appliqué des deux côtés.

Une image par comparaison x métrique : une ligne par modèle, l'écart relatif observé (point et
chiffre) et ses trois intervalles à 95 % : séries tirées une à une, sous-arbres géographiques
tirés en bloc, sous-arbres et motifs (ou rayons) tirés en bloc. Titre descriptif, sans
interprétation.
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
    "chronos2_in_context_grouped_mean": "Chronos-2 in-context",
    "timesfm3_in_context_clip": "TimesFM 3 in-context",
    "timesfm3_in_context_grouped_mean": "TimesFM 3 in-context",
    "timesfm25_clip": "TimesFM 2.5",
    "timesfm25_mean": "TimesFM 2.5",
    "moirai2_small_clip": "Moirai 2",
    "moirai2_small_mean": "Moirai 2",
    "chronos2_in_context_clip_mean": "Chronos-2 in-context",
    "timesfm3_in_context_clip_mean": "TimesFM 3 in-context",
    "timesfm25_clip_mean": "TimesFM 2.5",
    "moirai2_small_clip_mean": "Moirai 2",
}
METRIC = {"mase": "MASE", "rmsse": "RMSSE", "wrmsse": "WRMSSE"}
METHOD = {"mint_shrink": "MinT", "wls_struct": "WLS-struct", "none": "base"}
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
BETTER, WORSE = "#008a17", "#d03b3c"
SCHEMES = [  # (nom, couleur, libellé de légende)
    ("iid", "#9ec5ee", "séries tirées une à une"),
    ("subtree", "#3a7dc9", "sous-arbres tirés en bloc"),
    ("crossed", "#14365e", "sous-arbres et {prod} tirés en bloc"),
]


def fmt(v: float) -> str:
    return f"{v:+.1f} %".replace(".", ",").replace("-", "−")


def plot(df, models, title, subtitle, path, prod, note):
    fig, ax = plt.subplots(figsize=(5.4, 6.75), dpi=200)  # 1080 x 1350 px
    rows = [df[df["model"] == m] for m in models]
    rows = [(m, r) for m, r in zip(models, rows) if len(r)]
    y0 = list(range(len(rows)))[::-1]
    lo_all, hi_all = [0.0], [0.0]
    for yi, (m, r) in zip(y0, rows):
        for j, (s, color, _) in enumerate(SCHEMES):
            rs = r[r["scheme"] == s]
            if rs.empty:
                continue
            lo, hi = 100 * rs["lo"].item(), 100 * rs["hi"].item()
            yy = yi + 0.22 - 0.22 * j
            ax.plot([lo, hi], [yy, yy], color=color, lw=4.5, solid_capstyle="butt", zorder=2)
            lo_all.append(lo)
            hi_all.append(hi)
        v = 100 * r["rel_diff"].iloc[0]
        ax.scatter([v], [yi], s=46, color="white", edgecolors=INK, linewidths=1.4, zorder=4)
    lo, hi = min(lo_all), max(hi_all)
    pad = 0.06 * (hi - lo)
    col = hi + 0.34 * (hi - lo)
    ax.set_xlim(lo - pad, col + 0.02 * (hi - lo))
    for yi, (m, r) in zip(y0, rows):
        v = 100 * r["rel_diff"].iloc[0]
        ax.text(col, yi, fmt(v), va="center", ha="right", fontsize=13, color=INK, fontweight="bold")
    ax.set_yticks(y0, [NAMES.get(m, m) for m, _ in rows], fontsize=12, color=INK)
    ax.set_ylim(min(y0) - 0.6, max(y0) + 0.6)
    ax.axvline(0, color=INK, lw=1, zorder=1)
    from matplotlib.ticker import MaxNLocator

    ax.xaxis.set_major_locator(MaxNLocator(nbins=5, integer=True))
    ax.set_xticks([t for t in ax.get_xticks() if lo - pad <= t <= hi + pad])
    ax.grid(axis="x", color=GRID, lw=0.8, zorder=0)
    ax.xaxis.set_major_formatter(lambda x, _: f"{x:+.0f} %".replace("-", "−") if x else "0")
    ax.tick_params(axis="x", labelsize=10, colors=MUTED, length=0)
    ax.tick_params(axis="y", length=0)
    for s in ("top", "right", "left", "bottom"):
        ax.spines[s].set_visible(False)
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
    fig.text(
        0.06,
        0.965,
        title,
        fontsize=15 if len(title) < 42 else 13.5,
        fontweight="bold",
        color=INK,
        ha="left",
        va="top",
    )
    fig.text(0.06, 0.92, subtitle, fontsize=10.5, color=MUTED, ha="left", va="top")
    fig.text(
        0.06,
        0.893,
        "Point et chiffre : écart observé. Traits : intervalle à 95 %, séries",
        fontsize=10.5,
        color=MUTED,
        ha="left",
        va="top",
    )
    fig.text(
        0.06,
        0.866,
        "et périodes de test rééchantillonnées :",
        fontsize=10.5,
        color=MUTED,
        ha="left",
        va="top",
    )
    for j, (_, color, lab) in enumerate(SCHEMES):
        yl = 0.822 - 0.027 * j
        fig.lines.append(
            plt.Line2D(
                [0.08, 0.13],
                [yl, yl],
                transform=fig.transFigure,
                color=color,
                lw=4.5,
                solid_capstyle="butt",
            )
        )
        fig.text(0.15, yl, lab.format(prod=prod), fontsize=10, color=INK, va="center")
    fig.subplots_adjust(left=0.36, right=0.96, top=0.71, bottom=0.17)
    fig.text(0.06, 0.025, note, fontsize=9.5, color=MUTED, ha="left")
    fig.savefig(path, facecolor="white")
    plt.close(fig)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--csv", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--dataset", choices=["tourism", "tourism_mean", "m5"], required=True)
    p.add_argument("--level", default="Overall")
    args = p.parse_args()
    df = pd.read_csv(args.csv)
    df = df[df["level"] == args.level].copy()
    df[["ma", "meth_a"]] = df["a"].str.split("/", expand=True)
    df[["mb", "meth_b"]] = df["b"].str.split("/", expand=True)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    if args.dataset == "tourism":
        ref, prod, metrics = "ets_clip", "motifs", ["mase", "rmsse"]
        note = "TourismLarge, 555 séries, 12 années de test (2005-2016)."
        models = [
            "ets_clip",
            "chronos2_in_context_clip",
            "timesfm3_in_context_clip",
            "timesfm25_clip",
            "moirai2_small_clip",
        ]
        methods = ["mint_shrink"]
    elif args.dataset == "tourism_mean":
        ref, prod, metrics = "ets_clip", "motifs", ["mase", "rmsse"]
        note = "TourismLarge, 555 séries, 2005-2016, prévision = moyenne des quantiles."
        models = [
            "ets_clip",
            "chronos2_in_context_clip_mean",
            "timesfm3_in_context_clip_mean",
            "timesfm25_clip_mean",
            "moirai2_small_clip_mean",
        ]
        methods = ["mint_shrink"]
    else:
        ref, prod, metrics = "ets", "rayons", ["wrmsse", "mase"]
        note = "M5 (sous-échantillon), 2 114 séries, 6 fenêtres de 28 jours."
        models = [
            "ets",
            "chronos2_in_context_grouped_mean",
            "timesfm3_in_context_grouped_mean",
            "timesfm25_mean",
            "moirai2_small_mean",
        ]
        methods = ["wls_struct", "mint_shrink"]
    lvl = "" if args.level == "Overall" else f", niveau {args.level}"
    k = 1
    for metric in metrics:
        d = df[
            (df["metric"] == metric)
            & (df["mb"] == ref)
            & (df["meth_a"] == "none")
            & (df["meth_b"] == "none")
        ].rename(columns={"ma": "model"})
        if len(d):
            plot(
                d,
                models[1:],
                f"Écart de {METRIC[metric]} avec ETS, par modèle",
                f"Prévisions de base (sans réconciliation){lvl}",
                out / f"{k:02d}_ecart_ets_{metric}.png",
                prod,
                note,
            )
            k += 1
    if args.dataset == "tourism_mean":  # MinT des deux côtés
        for metric in metrics:
            d = df[
                (df["metric"] == metric)
                & (df["mb"] == ref)
                & (df["meth_a"] == "mint_shrink")
                & (df["meth_b"] == "mint_shrink")
            ].rename(columns={"ma": "model"})
            if len(d):
                plot(
                    d,
                    models[1:],
                    f"Écart de {METRIC[metric]} avec ETS + MinT, par modèle",
                    f"Les deux prévisions réconciliées par MinT{lvl}",
                    out / f"{k:02d}_ecart_ets_mint_{metric}.png",
                    prod,
                    note,
                )
                k += 1
    for method in methods:
        for metric in metrics:
            d = df[
                (df["metric"] == metric)
                & (df["ma"] == df["mb"])
                & (df["meth_a"] == method)
                & (df["meth_b"] == "none")
            ].rename(columns={"ma": "model"})
            if len(d):
                plot(
                    d,
                    models,
                    f"Impact de {METHOD[method]} sur le {METRIC[metric]}, par modèle",
                    f"Variation de l'erreur après {METHOD[method]}, contre la base{lvl}",
                    out / f"{k:02d}_impact_{METHOD[method].lower()}_{metric}.png",
                    prod,
                    note,
                )
                k += 1


if __name__ == "__main__":
    main()

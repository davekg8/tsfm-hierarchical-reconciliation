"""Figure épurée (format téléphone) : incohérence des prévisions de base, par année de test.

    python scripts/plot_incoherence_by_year.py \
        --inputs docs/results/tourism_large/data/12origins/base_incoherence.csv \
                 docs/results/tourism_large/data/tsfm_zoo/base_incoherence.csv \
        --out docs/results/tourism_large/figures/fig14_incoherence_par_annee.png

Une ligne par modèle. En ordonnée, l'incohérence relative (|écart à la somme des séries du
bas| / |prévision|, colonne rel_incoherence), moyenne des niveaux agrégés : le niveau du bas
est exclu, il est cohérent par construction (incohérence nulle). --level trace un seul niveau.
L'origine k correspond à l'année de test --last-year - k (origines espacées de 12 mois).
Titre descriptif, sans interprétation.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

# (nom affiché, couleur, style) : même couleur par famille, trait plein = in-context
STYLE = {
    "ets_clip": ("ETS", "#3a3a3a", "-", "o"),
    "chronos2_in_context_clip": ("Chronos-2 in-context", "#1f6fd1", "-", "s"),
    "chronos2_univariate_clip": ("Chronos-2", "#1f6fd1", "--", "s"),
    "timesfm3_in_context_clip": ("TimesFM 3 in-context", "#e07b00", "-", "^"),
    "timesfm3_univariate_clip": ("TimesFM 3", "#e07b00", "--", "^"),
    "timesfm25_clip": ("TimesFM 2.5", "#c0398f", "--", "D"),
    "moirai2_small_clip": ("Moirai 2", "#1a9e77", "--", "v"),
}
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"


def load(paths, level):
    df = pd.concat([pd.read_csv(p) for p in paths]).drop_duplicates(["model", "origin", "level"])
    if level:
        df = df[df["level"] == level]
    else:
        bottom = max(df["level"].unique(), key=lambda s: s.count("/"))
        df = df[df["level"] != bottom]
    out = df.groupby(["model", "origin"])["rel_incoherence"].mean().reset_index()
    out.attrs["n_levels"] = df["level"].nunique()
    return out


def plot(d, models, last_year, path, level, dataset):
    fig, ax = plt.subplots(figsize=(5.4, 6.75), dpi=200)  # 1080 x 1350 px
    fig.subplots_adjust(left=0.15, right=0.96, top=0.82, bottom=0.25)
    handles = []
    for m in models:
        sub = d[d["model"] == m].assign(year=lambda x: last_year - x["origin"]).sort_values("year")
        if sub.empty:
            continue
        name, color, ls, mk = STYLE.get(m, (m, MUTED, "-", "o"))
        (h,) = ax.plot(
            sub["year"],
            100 * sub["rel_incoherence"],
            color=color,
            ls=ls,
            lw=2.2 if m == "ets_clip" else 1.8,
            marker=mk,
            ms=5,
            mfc=color if ls == "-" else "white",
            mew=1.3,
            label=name,
            zorder=3,
        )
        handles.append(h)
    years = sorted(last_year - d["origin"].unique())
    ax.set_xticks(years[::2] if len(years) > 8 else years)
    ax.set_xlim(years[0] - 0.4, years[-1] + 0.4)
    ax.set_ylim(0, None)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f} %")
    ax.grid(axis="y", color=GRID, lw=0.8, zorder=0)
    ax.tick_params(labelsize=10, colors=MUTED, length=0)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#bdbdbd")
    ax.set_ylabel("Écart relatif à la somme des séries du bas", fontsize=10, color=MUTED)
    ax.set_xlabel("Année de test", fontsize=10.5, color=MUTED)
    ax.legend(
        handles=handles,
        loc="upper center",
        bbox_to_anchor=(0.47, -0.12),
        ncol=2,
        frameon=False,
        fontsize=10.5,
        handlelength=2.6,
        columnspacing=1.4,
        labelcolor=INK,
    )
    fig.text(
        0.06,
        0.965,
        "Incohérence des prévisions de base,\npar année de test",
        fontsize=15.5,
        fontweight="bold",
        color=INK,
        ha="left",
        va="top",
        linespacing=1.2,
    )
    n_lev = d.attrs.get("n_levels")
    scope = f"niveau {level}" if level else f"moyenne des {n_lev} niveaux agrégés"
    sub = f"{dataset}, avant réconciliation, {scope}"
    fig.text(0.06, 0.865, sub, fontsize=10.5, color=MUTED, ha="left", va="top")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, facecolor="white")
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--inputs", nargs="+", required=True, help="fichiers base_incoherence.csv")
    ap.add_argument("--out", required=True)
    ap.add_argument("--models", nargs="+", default=list(STYLE))
    ap.add_argument("--last-year", type=int, default=2016, help="année de test de l'origine 0")
    ap.add_argument("--level", default=None, help="un seul niveau (défaut : moyenne des agrégés)")
    ap.add_argument("--dataset", default="TourismLarge")
    a = ap.parse_args()
    d = load(a.inputs, a.level)
    plot(d, a.models, a.last_year, a.out, a.level, a.dataset)
    print(f"écrit : {a.out}")


if __name__ == "__main__":
    main()

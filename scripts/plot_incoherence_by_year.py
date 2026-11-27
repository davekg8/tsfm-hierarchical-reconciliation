"""Figure épurée (format paysage 1600 x 900) : incohérence des prévisions de base, par année de test.

    python scripts/plot_incoherence_by_year.py \
        --inputs docs/results/tourism_large/data/12origins/base_incoherence.csv \
                 docs/results/tourism_large/data/tsfm_zoo/base_incoherence.csv \
        --out docs/results/tourism_large/figures/fig14_incoherence_par_annee.png

En moyenne (règle finale) :

    python scripts/plot_incoherence_by_year.py \
        --inputs docs/results/tourism_large/data/mean_tail/base_incoherence.csv \
        --out docs/results/tourism_large/figures/tourism_mean/09_incoherence_par_annee.png

Une ligne par modèle. En ordonnée, l'incohérence relative (|écart à la somme des séries du
bas| / |prévision|, colonne rel_incoherence), moyenne des niveaux agrégés : le niveau du bas
est exclu, il est cohérent par construction (incohérence nulle). --level trace un seul niveau ;
--all-levels écrit une image par niveau agrégé (--out est alors un dossier), toutes avec la même
échelle verticale :

    python scripts/plot_incoherence_by_year.py --inputs ... --all-levels \
        --out docs/results/tourism_large/figures/incoherence_par_niveau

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
# Runs en moyenne (configs/tourism_mean*.yaml) : mêmes styles, noms suffixés « _mean »
STYLE.update({f"{k}_mean": v for k, v in list(STYLE.items()) if k != "ets_clip"})
# Niveaux de TourismLarge, en français (Country est le total)
LEVEL_NAMES = {
    "Country": "Total",
    "Country/State": "État",
    "Country/State/Zone": "Zone",
    "Country/State/Zone/Region": "Région",
    "Country/Purpose": "Motif",
    "Country/State/Purpose": "État × Motif",
    "Country/State/Zone/Purpose": "Zone × Motif",
    "Country/State/Zone/Region/Purpose": "Région × Motif",
}
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"


def read(paths):
    return pd.concat([pd.read_csv(p) for p in paths]).drop_duplicates(["model", "origin", "level"])


def aggregated_levels(df):
    """Niveaux agrégés, dans l'ordre du fichier (le niveau du bas est cohérent par construction)."""
    levels = list(dict.fromkeys(df["level"]))
    bottom = max(levels, key=lambda s: s.count("/"))
    return [lv for lv in levels if lv != bottom]


def load(df, level):
    if level:
        df = df[df["level"] == level]
    else:
        df = df[df["level"].isin(aggregated_levels(df))]
    out = df.groupby(["model", "origin"])["rel_incoherence"].mean().reset_index()
    out.attrs["n_levels"] = df["level"].nunique()
    return out


def y_limits(pct, from_zero=False):
    """Axe vertical resserré sur les courbes : un point très au-dessus des autres (valeur
    aberrante, plus de 3 IQR au-dessus du 3e quartile) est posé sur le bord haut, avec une
    flèche et sa valeur."""
    q1, q3 = pct.quantile([0.25, 0.75])
    span = pct[pct <= q3 + 3 * (q3 - q1)]
    pad = 0.08 * (span.max() - span.min())
    lo = 0 if from_zero else max(0, span.min() - pad)
    return lo, span.max() + pad


def plot(d, models, last_year, path, level, dataset, ylim=None):
    n_lev = d.attrs.get("n_levels")
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=200)  # 1600 x 900 px, paysage
    fig.subplots_adjust(left=0.08, right=0.70, top=0.80, bottom=0.13)
    d = d[d["model"].isin(models)].assign(
        year=lambda x: last_year - x["origin"], pct=lambda x: 100 * x["rel_incoherence"]
    )
    lo, hi = ylim or y_limits(d["pct"])
    handles = []
    for m in models:
        sub = d[d["model"] == m].sort_values("year")
        if sub.empty:
            continue
        name, color, ls, mk = STYLE.get(m, (m, MUTED, "-", "o"))
        y = sub["pct"].clip(upper=hi)
        (h,) = ax.plot(
            sub["year"],
            y,
            color=color,
            ls=ls,
            lw=2.2 if m == "ets_clip" else 1.8,
            marker=mk,
            ms=5,
            mfc=color if ls == "-" else "white",
            mew=1.3,
            label=name,
            zorder=3,
            clip_on=False,
        )
        handles.append(h)
        for _, r in sub[sub["pct"] > hi].iterrows():
            ax.annotate(
                f"{r['pct']:.1f} %".replace(".", ","),
                xy=(r["year"], hi),
                xytext=(10, -2),
                textcoords="offset points",
                fontsize=10,
                color=color,
                fontweight="bold",
                va="center",
            )
            ax.annotate(
                "",
                xy=(r["year"], hi + 0.06 * (hi - lo)),
                xytext=(r["year"], hi),
                arrowprops={"arrowstyle": "-|>", "color": color, "lw": 1.6},
                annotation_clip=False,
            )
    years = sorted(d["year"].unique())
    ax.set_xticks(years)
    ax.set_xlim(years[0] - 0.4, years[-1] + 0.4)
    ax.set_ylim(lo, hi)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f} %")
    ax.grid(axis="y", color=GRID, lw=0.8, zorder=0)
    ax.tick_params(labelsize=9.5, colors=MUTED, length=0)
    for s in ("top", "right", "left", "bottom"):
        ax.spines[s].set_visible(False)
    ax.set_ylabel("Écart relatif à la somme du bas", fontsize=9.5, color=MUTED)
    ax.set_xlabel("Année de test", fontsize=9.5, color=MUTED)
    ax.legend(
        handles=handles,
        loc="center left",
        bbox_to_anchor=(1.02, 0.5),
        frameon=False,
        fontsize=10,
        handlelength=2.6,
        labelspacing=0.9,
        labelcolor=INK,
    )
    if level:
        title = f"Incohérence des prévisions de base, niveau {LEVEL_NAMES.get(level, level)}"
        sub = f"Par année de test · {dataset}, avant réconciliation"
    else:
        title = "Incohérence des prévisions de base, par année de test"
        sub = f"{dataset}, avant réconciliation, moyenne des {n_lev} niveaux agrégés"
    fig.text(
        0.04,
        0.96,
        title,
        fontsize=15,
        fontweight="bold",
        color=INK,
        ha="left",
        va="top",
    )
    fig.text(0.04, 0.885, sub, fontsize=10.5, color=MUTED, ha="left", va="top")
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
    ap.add_argument("--all-levels", action="store_true", help="une image par niveau agrégé")
    ap.add_argument("--ylim", nargs=2, type=float, default=None, help="bornes en %%, ex. 0 25")
    ap.add_argument("--dataset", default="TourismLarge")
    a = ap.parse_args()
    raw = read(a.inputs)
    if not a.all_levels:
        plot(load(raw, a.level), a.models, a.last_year, a.out, a.level, a.dataset, a.ylim)
        print(f"écrit : {a.out}")
        return
    levels = aggregated_levels(raw)
    per = {lv: load(raw, lv) for lv in levels}
    pct = pd.concat(
        [100 * x.loc[x["model"].isin(a.models), "rel_incoherence"] for x in per.values()]
    )
    ylim = a.ylim or y_limits(pct, from_zero=True)  # même échelle pour tous les niveaux
    for i, lv in enumerate(levels, 1):
        slug = LEVEL_NAMES.get(lv, lv).lower().replace(" × ", "_").replace("é", "e")
        path = Path(a.out) / f"{i:02d}_incoherence_{slug}.png"
        plot(per[lv], a.models, a.last_year, path, lv, a.dataset, ylim)
        print(f"écrit : {path}")


if __name__ == "__main__":
    main()

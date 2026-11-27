"""Figures épurées de TourismLarge en moyenne (configs/tourism_mean_tail.yaml), une idée par image.

Compare la règle finale (moyenne des quantiles, queue exponentielle pour TimesFM 2.5, Moirai 2 et
Chronos-Bolt) aux campagnes en médiane (tourism_12origins.yaml, tourism_tsfm_zoo.yaml).

    python scripts/plot_tourism_mean.py \
        --mean docs/results/tourism_large/data/mean_tail \
        --median docs/results/tourism_large/data/12origins docs/results/tourism_large/data/tsfm_zoo \
        --out docs/results/tourism_large/figures/tourism_mean

Reprend le style de scripts/plot_m5_mean.py : titres descriptifs, barres au format téléphone,
courbes en paysage, matplotlib seul.
"""

from __future__ import annotations

import argparse
import importlib.util
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

_spec = importlib.util.spec_from_file_location("pm", Path(__file__).with_name("plot_m5_mean.py"))
pm = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pm)

pm.NAMES = {
    "ets_clip": "ETS",
    "chronos2_in_context_clip": "Chronos-2 in-context",
    "timesfm3_in_context_clip": "TimesFM 3 in-context",
    "chronos2_univariate_clip": "Chronos-2",
    "timesfm3_univariate_clip": "TimesFM 3",
    "timesfm25_clip": "TimesFM 2.5",
    "moirai2_small_clip": "Moirai 2",
    "chronos_bolt_small_clip": "Chronos-Bolt",
}
pm.MODELS = list(pm.NAMES)
TSFM = pm.MODELS[1:]
NOTE = (
    "TourismLarge, 555 séries, 12 années de test (2005-2016), pics nettoyés. Moyenne : "
    "queue corrigée pour TimesFM 2.5, Moirai 2, Chronos-Bolt."
)
NOTE_BARS = "TourismLarge, 555 séries, tests 2005-2016, pics nettoyés."
AGG = [
    "Country", "Country/State", "Country/State/Zone", "Country/State/Zone/Region",
    "Country/Purpose", "Country/State/Purpose", "Country/State/Zone/Purpose",
]


def load(paths, name):
    df = pd.concat([pd.read_csv(Path(p) / name) for p in paths])
    df["m"] = df["model"].map(pm.base)
    keys = [c for c in ("m", "method", "origin", "level") if c in df.columns]
    return df[df["m"].isin(pm.MODELS)].drop_duplicates(keys)


def impact(acc, method, metric, level="Overall"):
    a = acc[acc["level"] == level].groupby(["m", "method"])[metric].mean().unstack()
    return 100 * (a[method] / a["none"] - 1)


def vs_ets(acc, metric, method="none"):
    a = acc[(acc["level"] == "Overall") & (acc["method"] == method)].groupby("m")[metric].mean()
    return 100 * (a / a["ets_clip"] - 1)


def incoherence(inc):
    return 100 * inc[inc["level"].isin(AGG)].groupby("m")["rel_incoherence"].mean()


def year_lines(med, mean, metric, path):
    """Écart à ETS par année de test, Chronos-2 in-context, médiane contre moyenne."""

    def by_year(acc):
        a = acc[(acc["level"] == "Overall") & (acc["method"] == "none")]
        p = a.pivot_table(index="origin", columns="m", values=metric)
        return 100 * (p["chronos2_in_context_clip"] / p["ets_clip"] - 1)

    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=200)
    for acc, lab, c, mk in ((med, "Prévision = médiane", pm.MED, "s"),
                            (mean, "Prévision = moyenne", pm.MEAN, "o")):
        s = by_year(acc)
        years = 2016 - s.index.to_numpy()
        o = np.argsort(years)
        ax.plot(years[o], s.to_numpy()[o], color=c, lw=2, marker=mk, ms=6.5, label=lab, zorder=3)
    ax.axhline(0, color=pm.INK, lw=1, zorder=1)
    ax.set_xticks(range(2005, 2017))
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:+.0f} %".replace("-", "−") if v else "0")
    ax.grid(axis="y", color=pm.GRID, lw=0.8, zorder=0)
    ax.tick_params(colors=pm.MUTED, length=0, labelsize=10)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xlabel("Année de test", fontsize=10.5, color=pm.MUTED)
    ax.set_ylabel(f"{pm.METRICS[metric]} : écart à ETS", fontsize=10.5, color=pm.MUTED)
    ax.legend(loc="center left", bbox_to_anchor=(1.01, 0.5), frameon=False, fontsize=10.5)
    fig.text(0.04, 0.96, f"Écart de {pm.METRICS[metric]} de Chronos-2 in-context à ETS, par année",
             fontsize=15, fontweight="bold", color=pm.INK, va="top")
    fig.text(0.04, 0.895, "Prévisions de base, sans réconciliation ; sous 0 : erreur plus faible "
             "qu'ETS.", fontsize=10.5, color=pm.MUTED, va="top")
    fig.subplots_adjust(left=0.09, right=0.74, top=0.82, bottom=0.17)
    fig.text(0.04, 0.02, NOTE, fontsize=8, color=pm.MUTED)
    fig.savefig(path, facecolor="white")
    plt.close(fig)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--mean", required=True)
    p.add_argument("--median", nargs="+", required=True)
    p.add_argument("--out", required=True)
    a = p.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    med, mean = load(a.median, "accuracy_by_level.csv"), load([a.mean], "accuracy_by_level.csv")
    imed, imean = load(a.median, "base_incoherence.csv"), load([a.mean], "base_incoherence.csv")

    pm.paired_bars(incoherence(imed), incoherence(imean),
                   "Incohérence des prévisions de base, par modèle",
                   ["Écart relatif à la somme du bas, moyenne des 7 niveaux agrégés",
                    "et des 12 années de test."],
                   out / "01_incoherence_mediane_moyenne.png", NOTE_BARS,
                   fmt=lambda v: f"{v:.1f} %".replace(".", ","), signed=False)
    figs = [
        ("02", impact(med, "bu", "rmsse", "Country"), impact(mean, "bu", "rmsse", "Country"),
         "Impact de Bottom-Up sur le RMSSE du Total", "bu_total_rmsse"),
        ("03", impact(med, "mint_shrink", "rmsse"), impact(mean, "mint_shrink", "rmsse"),
         "Impact de MinT sur le RMSSE, par modèle", "mint_rmsse"),
        ("04", impact(med, "mint_shrink", "mase"), impact(mean, "mint_shrink", "mase"),
         "Impact de MinT sur le MASE, par modèle", "mint_mase"),
    ]
    for num, vm, va, title, slug in figs:
        pm.paired_bars(vm, va, title,
                       ["Variation de l'erreur par rapport aux prévisions de base,",
                        "moyenne des 12 années de test."],
                       out / f"{num}_impact_{slug}.png", NOTE_BARS)
    pm.MODELS = TSFM  # écart à ETS : ETS n'a pas de barre
    for num, metric in (("05", "mase"), ("06", "rmsse")):
        pm.paired_bars(vs_ets(med, metric), vs_ets(mean, metric),
                       f"{pm.METRICS[metric]} des prévisions de base : écart à ETS",
                       ["Erreur du modèle par rapport à celle d'ETS (pics nettoyés),",
                        "moyenne des 12 années de test, sans réconciliation."],
                       out / f"{num}_ecart_ets_{metric}.png", NOTE_BARS)
    for num, metric in (("07", "mase"), ("08", "rmsse")):
        year_lines(med, mean, metric, out / f"{num}_ecart_ets_par_annee_{metric}.png")
    print("Figures dans", out)


if __name__ == "__main__":
    main()

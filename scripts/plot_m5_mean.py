"""Figures épurées du run M5 en moyenne (configs/m5_mean.yaml), une idée par image.

    python scripts/plot_m5_mean.py --mean <dossier m5_mean> --median <dossier m5_subset> \
        --out docs/results/tourism_large/figures/m5_mean

<dossier> contient accuracy_by_level.csv et base_incoherence.csv (Drive :
MyDrive/tsfm-hier/results/m5_mean/M5_ipd20_s42 et .../m5_subset/M5_ipd20_s42).
Titres descriptifs, sans interprétation ; barres au format téléphone (1080 x 1350),
courbes en paysage (1600 x 900) ; matplotlib seul.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import colormaps

INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
NEG_BAR, POS_BAR = "#a8dbb0", "#f3b3b3"  # barres claires : les points restent lisibles
NEG_TXT, POS_TXT = "#008a17", "#d03b3c"
MED, MEAN, NEUTRAL, REF = "#f0b37e", "#2f6fd0", "#a9cdf5", "#c4c4c4"

NAMES = {
    "ets": "ETS",
    "croston_sba": "Croston SBA",
    "chronos2_in_context_grouped": "Chronos-2 in-context",
    "timesfm3_in_context_grouped": "TimesFM 3 in-context",
    "timesfm25": "TimesFM 2.5",
    "moirai2_small": "Moirai 2",
    "chronos2_univariate": "Chronos-2",
    "timesfm3_univariate": "TimesFM 3",
    "chronos_bolt_base": "Chronos-Bolt",
}
MODELS = list(NAMES)
METHODS = {"mint_shrink": "MinT", "bu": "Bottom-Up", "wls_struct": "WLS-struct"}
METRICS = {"rmsse": "RMSSE", "mase": "MASE", "wrmsse": "WRMSSE"}
# origine -> premier jour de la fenêtre de test de 28 jours
WINDOWS = {0: "23/05", 1: "25/04", 2: "28/03", 3: "29/02", 4: "01/02", 5: "04/01"}
UPPER = [
    "Total", "State", "Store", "Category", "Department",
    "State/Category", "State/Department", "Store/Category", "Store/Department",
]
NOTE6 = "M5, 2 114 séries (12 niveaux), 6 fenêtres de test de 28 jours (janv.-juin 2016)."
NOTE3 = "M5, 2 114 séries (12 niveaux), 3 fenêtres de test de 28 jours (mars-juin 2016)."


def base(m: str) -> str:
    return m[: -len("_mean")] if m.endswith("_mean") else m


def pct(v: float) -> str:
    return f"{v:+.1f} %".replace(".", ",").replace("-", "−")


def _style_x(ax, lo, hi, pad, fmt_pct=True):
    ax.axvline(0, color=INK, lw=1, zorder=1)
    ax.set_xlim(lo - pad, hi + pad)
    ax.grid(axis="x", color=GRID, lw=0.8, zorder=0)
    if fmt_pct:
        ax.xaxis.set_major_formatter(lambda x, _: f"{x:+.0f} %".replace("-", "−") if x else "0")
    ax.tick_params(axis="x", labelsize=10, colors=MUTED, length=0)
    ax.tick_params(axis="y", length=0)
    for s in ax.spines.values():
        s.set_visible(False)


def _reading(ax):
    for txt, ha, color in (("◀ erreur plus faible  ", "right", NEG_TXT), ("  erreur plus forte ▶", "left", POS_TXT)):
        ax.text(0.5, -0.075, txt, transform=ax.transAxes, ha=ha, va="top", fontsize=11,
                color=color, fontweight="bold")


def _header(fig, title, lines):
    fig.text(0.05, 0.965, title, fontsize=15 if len(title) <= 42 else 13.5, fontweight="bold", color=INK, ha="left", va="top")
    for i, line in enumerate(lines):
        fig.text(0.05, 0.92 - 0.028 * i, line, fontsize=10.5 if len(line) <= 72 else 9.8, color=MUTED, ha="left", va="top")


def _window_legend(fig, origins, cols):
    """Légende des fenêtres : une pastille par fenêtre, dans l'ordre chronologique."""
    fig.text(0.05, 0.85, "Points : chaque fenêtre de test (premier jour, 2016)", fontsize=10,
             color=MUTED, va="center")
    for i, o in enumerate(sorted(origins, reverse=True)):
        x = 0.05 + i * 0.15
        fig.text(x, 0.82, "●", fontsize=14, color=cols[o], va="center")
        fig.text(x + 0.037, 0.82, WINDOWS[o], fontsize=10, color=MUTED, va="center")


def impact_bars(acc, method, metric, level, path, note):
    """Barre = variation moyenne (rapport des moyennes sur les fenêtres), point = une fenêtre."""
    a = acc[acc["level"] == level].copy()
    a["m"] = a["model"].map(base)
    piv = a.pivot_table(index=["m", "origin"], columns="method", values=metric)
    by_o = 100 * (piv[method] / piv["none"] - 1)
    mean = a.groupby(["m", "method"])[metric].mean().unstack()
    g = 100 * (mean[method] / mean["none"] - 1)
    models = [m for m in MODELS if m in g.index]
    fig, ax = plt.subplots(figsize=(5.4, 6.75), dpi=200)
    y = np.arange(len(models))[::-1]
    vals = g.reindex(models).to_numpy()
    ax.barh(y, vals, color=[NEG_BAR if v < 0 else POS_BAR for v in vals], height=0.62, zorder=2)
    cmap = colormaps["YlOrBr"]
    origins = sorted(a["origin"].unique())
    cols = {o: cmap(0.35 + 0.65 * (len(origins) - 1 - i) / max(1, len(origins) - 1)) for i, o in enumerate(origins)}
    pts = []
    for yi, m in zip(y, models):
        for o in origins:
            v = by_o.get((m, o), np.nan)
            ax.scatter(v, yi, color=cols[o], s=34, edgecolors="white", linewidths=0.6, zorder=3)
            pts.append(v)
    allv = np.r_[vals, pts, 0]
    lo, hi = np.nanmin(allv), np.nanmax(allv)
    span = hi - lo
    col = hi + 0.40 * span
    for yi, v in zip(y, vals):
        ax.text(col, yi, pct(v), va="center", ha="right", fontsize=13, fontweight="bold",
                color=INK if abs(v) < 0.05 else NEG_TXT if v < 0 else POS_TXT)
    _style_x(ax, lo, col, 0.04 * span)
    ax.set_yticks(y, [NAMES[m] for m in models], fontsize=12, color=INK)
    for t, m in zip(ax.get_yticklabels(), models):
        if m == "ets":
            t.set_fontweight("bold")
    _reading(ax)
    mname, metname = METHODS.get(method, method), METRICS[metric]
    lvl = "" if level == "Overall" else f" du niveau {level}"
    _header(fig, f"Impact de {mname} sur le {metname}{lvl}, par modèle",
            [f"Variation de l'erreur après {mname}, par rapport aux prévisions de base",
             "Barre et chiffre : moyenne des 6 fenêtres."])
    # légende discrète des fenêtres
    _window_legend(fig, origins, cols)
    fig.subplots_adjust(left=0.33, right=0.96, top=0.78, bottom=0.15)
    fig.text(0.05, 0.025, note, fontsize=8.8, color=MUTED, ha="left")
    fig.savefig(path, facecolor="white")
    plt.close(fig)


def paired_bars(med, mean, title, sub, path, note, fmt=pct, signed=True):
    """Deux barres par modèle (médiane, moyenne) ; chiffre au bout de chaque barre."""
    models = [m for m in MODELS if m in med.index and m in mean.index]
    fig, ax = plt.subplots(figsize=(5.4, 6.75), dpi=200)
    y = np.arange(len(models))[::-1] * 1.0
    h = 0.36
    vm, va = med.reindex(models).to_numpy(), mean.reindex(models).to_numpy()
    ax.barh(y + h / 2, vm, height=h, color=MED, zorder=2, label="Prévision = médiane")
    ax.barh(y - h / 2, va, height=h, color=MEAN, zorder=2, label="Prévision = moyenne")
    lo, hi = min(0, np.nanmin([vm, va])), np.nanmax([vm, va])
    span = hi - lo
    for yy, v in [*zip(y + h / 2, vm), *zip(y - h / 2, va)]:
        ax.text(v + 0.015 * span if v >= 0 else 0.015 * span, yy, fmt(v), va="center", ha="left",
                fontsize=10.5, fontweight="bold",
                color=(NEG_TXT if v < 0 else POS_TXT) if signed else INK)
    _style_x(ax, lo, hi + 0.25 * span, 0.03 * span, fmt_pct=signed)
    ax.set_yticks(y, [NAMES[m] for m in models], fontsize=12, color=INK)
    if signed:
        _reading(ax)
    _header(fig, title, sub)
    h_, l_ = ax.get_legend_handles_labels()
    fig.legend(h_, l_, loc="center left", bbox_to_anchor=(0.04, 0.84), ncol=2, frameon=False,
               fontsize=10.5, handlelength=1.2)
    fig.subplots_adjust(left=0.33, right=0.96, top=0.80, bottom=0.15)
    fig.text(0.05, 0.025, note, fontsize=8.8, color=MUTED, ha="left")
    fig.savefig(path, facecolor="white")
    plt.close(fig)


def value_bars(vals, by_o, title, sub, path, note):
    """Valeur absolue par modèle (barre = moyenne, points = fenêtres), ETS en gris."""
    models = [m for m in MODELS if m in vals.index]
    fig, ax = plt.subplots(figsize=(5.4, 6.75), dpi=200)
    y = np.arange(len(models))[::-1]
    v = vals.reindex(models).to_numpy()
    ax.barh(y, v, color=[REF if m == "ets" else NEUTRAL for m in models], height=0.62, zorder=2)
    cmap = colormaps["YlOrBr"]
    origins = sorted(by_o.index.get_level_values(1).unique())
    cols = {o: cmap(0.35 + 0.65 * (len(origins) - 1 - i) / max(1, len(origins) - 1)) for i, o in enumerate(origins)}
    pts = []
    for yi, m in zip(y, models):
        for o in origins:
            p = by_o.get((m, o), np.nan)
            ax.scatter(p, yi, color=cols[o], s=34, edgecolors="white", linewidths=0.6, zorder=3)
            pts.append(p)
    hi = np.nanmax(np.r_[v, pts])
    col = hi * 1.22
    for yi, x in zip(y, v):
        ax.text(col, yi, f"{x:.3f}".replace(".", ","), va="center", ha="right", fontsize=13,
                fontweight="bold", color=INK)
    ax.set_xlim(0, col * 1.01)
    ax.grid(axis="x", color=GRID, lw=0.8, zorder=0)
    ax.xaxis.set_major_formatter(lambda x, _: f"{x:.1f}".replace(".", ","))
    ax.tick_params(axis="x", labelsize=10, colors=MUTED, length=0)
    ax.tick_params(axis="y", length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_yticks(y, [NAMES[m] for m in models], fontsize=12, color=INK)
    _header(fig, title, sub)
    _window_legend(fig, origins, cols)
    fig.subplots_adjust(left=0.33, right=0.96, top=0.78, bottom=0.12)
    fig.text(0.05, 0.025, note, fontsize=8.8, color=MUTED, ha="left")
    fig.savefig(path, facecolor="white")
    plt.close(fig)


STYLE = {
    "ets": ("#3a3a3a", "-", "o", True),
    "croston_sba": ("#8c8c8c", "-", "s", True),
    "chronos2_in_context_grouped": ("#1f6fd6", "-", "s", True),
    "chronos2_univariate": ("#1f6fd6", "--", "s", False),
    "timesfm3_in_context_grouped": ("#e07b00", "-", "^", True),
    "timesfm3_univariate": ("#e07b00", "--", "^", False),
    "timesfm25": ("#c0398f", "--", "D", False),
    "moirai2_small": ("#159a73", "--", "v", False),
    "chronos_bolt_base": ("#7a4fc9", "--", "P", False),
}


def incoherence_lines(inc, path, levels, subtitle):
    """Une courbe par modèle : incohérence moyenne des niveaux `levels`, par fenêtre de test."""
    d = inc[inc["level"].isin(levels)].copy()
    d["m"] = d["model"].map(base)
    t = 100 * d.groupby(["m", "origin"])["rel_incoherence"].mean().unstack()
    order = sorted(WINDOWS, reverse=True)  # chronologique
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=200)
    x = np.arange(len(order))
    for m in MODELS:
        if m not in t.index:
            continue
        c, ls, mk, filled = STYLE[m]
        ax.plot(x, t.loc[m, order], color=c, ls=ls, lw=2, marker=mk, ms=6.5,
                mfc=c if filled else "white", mec=c, mew=1.6, label=NAMES[m], zorder=3)
    ax.set_xticks(x, [WINDOWS[o] for o in order], fontsize=10, color=MUTED)
    ax.set_xlabel("Fenêtre de test (premier jour, 2016)", fontsize=10.5, color=MUTED)
    ax.set_ylabel("Écart relatif à la somme du bas", fontsize=10.5, color=MUTED)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f} %")
    ax.grid(axis="y", color=GRID, lw=0.8, zorder=0)
    ax.tick_params(colors=MUTED, length=0, labelsize=10)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_ylim(0, None)
    ax.legend(loc="center left", bbox_to_anchor=(1.01, 0.5), frameon=False, fontsize=10.5)
    fig.text(0.04, 0.96, "Incohérence des prévisions de base, par fenêtre de test", fontsize=15,
             fontweight="bold", color=INK, va="top")
    fig.text(0.04, 0.895, subtitle, fontsize=10.5, color=MUTED, va="top")
    fig.subplots_adjust(left=0.08, right=0.71, top=0.82, bottom=0.14)
    fig.savefig(path, facecolor="white")
    plt.close(fig)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--mean", required=True)
    p.add_argument("--median", required=True)
    p.add_argument("--out", required=True)
    args = p.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    acc = pd.read_csv(Path(args.mean) / "accuracy_by_level.csv")
    acc = acc[acc["model"] != "seasonal_naive"]
    med = pd.read_csv(Path(args.median) / "accuracy_by_level.csv")
    inc = pd.read_csv(Path(args.mean) / "base_incoherence.csv")
    inc_med = pd.read_csv(Path(args.median) / "base_incoherence.csv")

    # 01 : Bottom-Up sur le RMSSE du Total, médiane contre moyenne (3 mêmes fenêtres)
    def bu_impact(a):
        a = a[(a["level"] == "Total") & (a["origin"] <= 2)].copy()
        a["m"] = a["model"].map(base)
        t = a.groupby(["m", "method"])["rmsse"].mean().unstack()
        return 100 * (t["bu"] / t["none"] - 1)

    paired_bars(bu_impact(med), bu_impact(acc),
                "Impact de Bottom-Up sur le RMSSE du Total",
                ["Variation de l'erreur du Total quand il est remplacé par la somme",
                 "des prévisions du bas, selon la prévision ponctuelle des TSFM"],
                out / "01_impact_bu_total_mediane_moyenne.png", NOTE3)

    # 02 : incohérence du Total, médiane contre moyenne (3 mêmes fenêtres)
    def inc_total(i):
        i = i[(i["level"] == "Total") & (i["origin"] <= 2)].copy()
        i["m"] = i["model"].map(base)
        return 100 * i.groupby("m")["rel_incoherence"].mean()

    paired_bars(inc_total(inc_med), inc_total(inc),
                "Incohérence du Total, prévisions de base",
                ["Écart relatif entre la prévision du Total et la somme des",
                 "prévisions du bas, selon la prévision ponctuelle des TSFM"],
                out / "02_incoherence_total_mediane_moyenne.png", NOTE3,
                fmt=lambda v: f"{v:.1f} %".replace(".", ","), signed=False)

    # 03 : WRMSSE des prévisions de base
    a = acc[(acc["level"] == "Overall") & (acc["method"] == "none")].copy()
    a["m"] = a["model"].map(base)
    value_bars(a.groupby("m")["wrmsse"].mean(), a.set_index(["m", "origin"])["wrmsse"],
               "WRMSSE des prévisions de base, par modèle",
               ["Sans réconciliation, moyenne des 12 niveaux pondérés en dollars",
                "Barre et chiffre : moyenne des 6 fenêtres."],
               out / "03_wrmsse_base.png", NOTE6)

    # 04-07 : impact de MinT et de WLS-struct
    n = 4
    for method, metric in [("mint_shrink", "wrmsse"), ("mint_shrink", "rmsse"),
                           ("mint_shrink", "mase"), ("wls_struct", "wrmsse")]:
        tag = METHODS[method].lower().replace("-", "_")
        impact_bars(acc, method, metric, "Overall", out / f"{n:02d}_impact_{tag}_{metric}.png", NOTE6)
        n += 1

    # 08 : incohérence par fenêtre (niveaux au-dessus de l'article)
    incoherence_lines(inc[inc["model"] != "seasonal_naive"], out / "08_incoherence_par_fenetre.png",
                      UPPER, "M5, avant réconciliation, moyenne des 9 niveaux agrégés au-dessus de l'article")


if __name__ == "__main__":
    main()

"""Figures épurées (format téléphone) du gain d'une méthode de réconciliation par modèle.

    python scripts/plot_reconciliation_gain.py \
        --table docs/results/tourism_large/data/recon_gain/gain_table.csv \
        --out docs/results/tourism_large/figures --prefix fig12_gain_mint

Une image par métrique : une barre par modèle, gain relatif (%) de --method sur les
prévisions de base, la référence (ETS) en gris, les modèles de fondation en bleu.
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
TITLES = {
    "rmsse": ("Erreur quadratique (RMSSE)", "MinT aide les modèles de fondation\nautant qu'ETS"),
    "mase": ("Erreur absolue (MASE)", "MinT pénalise les modèles\nde fondation, pas ETS"),
    "wrmsse": ("WRMSSE", "Gain de MinT par modèle"),
}
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
REF, TSFM = "#8c8c8c", "#257de0"


def plot(g: pd.DataFrame, models, ref: str, metric: str, path: Path, subtitle_extra: str):
    g = g.set_index("model").reindex(models).dropna(subset=["gain"])
    vals = 100 * g["gain"]
    labels = [NAMES.get(m, m) for m in g.index]
    fig, ax = plt.subplots(figsize=(5.4, 6.75), dpi=200)  # 1080 x 1350 px
    y = range(len(vals))[::-1]
    colors = [REF if m == ref else TSFM for m in g.index]
    ax.barh(list(y), vals, color=colors, height=0.6)
    span = max(abs(vals.min()), abs(vals.max()))
    for yi, v in zip(y, vals):
        off = 0.04 * span
        ax.text(
            v + (off if v >= 0 else -off),
            yi,
            f"{v:+.1f} %".replace(".", ","),
            va="center",
            ha="left" if v >= 0 else "right",
            fontsize=13,
            color=INK,
            fontweight="bold",
        )
    ax.set_yticks(list(y), labels, fontsize=12, color=INK)
    for yt, m in zip(ax.get_yticklabels(), g.index):
        if m == ref:
            yt.set_fontweight("bold")
    ax.axvline(0, color=INK, lw=1)
    lo = min(0, vals.min()) - 0.45 * span
    hi = max(0, vals.max()) + 0.45 * span
    ax.set_xlim(lo, hi)
    ax.set_xticks([])
    for s in ("top", "right", "bottom", "left"):
        ax.spines[s].set_visible(False)
    ax.tick_params(axis="y", length=0)
    head, msg = TITLES.get(metric, (metric.upper(), ""))
    fig.text(
        0.06,
        0.97,
        msg,
        fontsize=17,
        fontweight="bold",
        color=INK,
        ha="left",
        va="top",
        linespacing=1.15,
    )
    fig.text(0.06, 0.835, f"{head} : effet de MinT", fontsize=12, color=MUTED, ha="left")
    fig.text(0.06, 0.03, subtitle_extra, fontsize=10, color=MUTED, ha="left")
    fig.subplots_adjust(left=0.36, right=0.97, top=0.80, bottom=0.09)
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
    p.add_argument(
        "--note", default="Négatif = mieux. TourismLarge, 555 séries, 12 années de test."
    )
    args = p.parse_args()
    t = pd.read_csv(args.table)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for metric, g in t[t["method"] == args.method].groupby("metric", sort=False):
        plot(g, args.models, args.ref, metric, out / f"{args.prefix}_{metric}.png", args.note)


if __name__ == "__main__":
    main()

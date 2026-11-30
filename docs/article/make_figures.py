"""Figures de l'article (matplotlib seul), conventions d'article scientifique :
pas de titre dans l'image (la légende numérotée est dans le LaTeX), axes et unités étiquetés,
police lisible à la largeur du texte (figures de 6,3 pouces, police 8-9 pt), intervalles de
confiance quand ils existent, lisible en niveaux de gris (hachures, formes de marqueurs).
Règles propres au projet conservées : pas d'interprétation dans l'image, valeurs négatives
(erreur plus faible) dans une couleur distincte, valeurs centrées sur leur barre.

Lit uniquement les CSV du dépôt au commit de la PR #30.
Usage : python make_figures.py <racine du dépôt> <dossier de sortie>
"""
import sys
import pathlib

import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

ROOT = pathlib.Path(sys.argv[1])
OUT = pathlib.Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
D = ROOT / "docs/results/tourism_large/data"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 8.5, "axes.labelsize": 8.5,
    "xtick.labelsize": 8, "ytick.labelsize": 8, "legend.fontsize": 7.5,
    "axes.spines.top": False, "axes.spines.right": False,
    "pdf.fonttype": 42, "savefig.bbox": "tight", "savefig.pad_inches": 0.02,
})
W = 6.3                           # largeur utile du texte (pouces)
NEG, POS = "#00695c", "#e08a2c"   # erreur plus faible (sombre) / plus forte (clair) : distincts en gris
DARK, LIGHT = "#404040", "#ffffff"
BOTTOM = "Country/State/Zone/Region/Purpose"
MODELS = {  # nom court -> (modèle en médiane, modèle en moyenne / règle finale)
    "ETS": ("ets_clip", "ets_clip"),
    "Chronos-2 IC": ("chronos2_in_context_clip", "chronos2_in_context_clip_mean"),
    "Chronos-2": ("chronos2_univariate_clip", "chronos2_univariate_clip_mean"),
    "TimesFM 3 IC": ("timesfm3_in_context_clip", "timesfm3_in_context_clip_mean"),
    "TimesFM 3": ("timesfm3_univariate_clip", "timesfm3_univariate_clip_mean"),
    "TimesFM 2.5": ("timesfm25_clip", "timesfm25_clip_mean"),
    "Moirai 2": ("moirai2_small_clip", "moirai2_small_clip_mean"),
    "Chronos-Bolt": ("chronos_bolt_small_clip", "chronos_bolt_small_clip_mean"),
}
ORDER = list(MODELS)
h = 0.38


def fr(x, d=1, sign=False):
    s = f"{x:+.{d}f}" if sign else f"{x:.{d}f}"
    return s.replace(".", ",").replace("-", "−")


def save(fig, name):
    fig.savefig(OUT / f"{name}.pdf")
    fig.savefig(OUT / f"{name}.png", dpi=200)
    plt.close(fig)


WHITEBOX = dict(boxstyle="square,pad=0.1", fc="white", ec="none")

# ---------------------------------------------------------------- Figure 1
def incoherence(folder):
    d = pd.read_csv(D / folder / "base_incoherence.csv")
    d = d[d.level != BOTTOM]
    return d.groupby(["model", "level"]).rel_incoherence.mean().groupby("model").mean() * 100


inc_med = pd.concat([incoherence("12origins"), incoherence("tsfm_zoo")])
inc_med = inc_med[~inc_med.index.duplicated()]
inc_mean = incoherence("mean_tail")
fig, ax = plt.subplots(figsize=(W, 2.9))
for i, m in enumerate(ORDER):
    for off, val, face, hatch, tc in [(-h / 2, inc_med[MODELS[m][0]], LIGHT, "////", "black"),
                                      (h / 2, inc_mean[MODELS[m][1]], DARK, None, "white")]:
        ax.barh(i + off, val, h, color=face, edgecolor="black", linewidth=0.6, hatch=hatch)
        ax.text(val / 2, i + off, fr(val), ha="center", va="center", fontsize=7, color=tc,
                bbox=WHITEBOX if hatch else None)
ax.set_yticks(range(len(ORDER)), ORDER)
ax.invert_yaxis()
ax.set_xlabel("Incohérence relative des prévisions de base (%), moyenne des 7 niveaux agrégés et des 12 années")
ax.legend(handles=[Patch(fc=LIGHT, ec="black", hatch="////", label="Médiane (q0,5)"),
                   Patch(fc=DARK, ec="black", label="Moyenne des quantiles (règle finale)")],
          frameon=False, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2)
save(fig, "fig1_incoherence_tourism")


# ---------------------------------------------------------------- Figure 2
def gap_by_year(folder, model, met):
    d = pd.read_csv(D / folder / "accuracy_by_level.csv")
    d = d[(d.level == "Overall") & (d.method == "none")]
    a = d[d.model == model].set_index("origin")[met]
    b = d[d.model == "ets_clip"].set_index("origin")[met]
    s = (a / b - 1) * 100
    s.index = 2016 - s.index          # origine 0 = année de test 2016
    return s.sort_index()


fig, axes = plt.subplots(1, 2, figsize=(W, 2.5), sharey=True)
for ax, met, lab in zip(axes, ["mase", "rmsse"], ["(a) MASE", "(b) RMSSE"]):
    for folder, mod, ls, mk, mfc, name in [
            ("12origins", "chronos2_in_context_clip", "--", "o", "white", "Médiane (q0,5)"),
            ("mean_tail", "chronos2_in_context_clip_mean", "-", "s", DARK, "Moyenne des quantiles")]:
        s = gap_by_year(folder, mod, met)
        ax.plot(s.index, s.values, ls=ls, marker=mk, ms=4, color=DARK, mfc=mfc, lw=1, label=name)
    ax.axhline(0, color="black", lw=0.6)
    ax.set_xticks(range(2005, 2017, 2))
    ax.set_xlabel("Année de test")
    ax.set_title(lab, loc="left", fontsize=8.5)
    ax.text(0.02, 0.03, "erreur plus faible qu'ETS", transform=ax.transAxes, ha="left", color=NEG, fontsize=7)
    ax.text(0.02, 0.97, "erreur plus forte qu'ETS", transform=ax.transAxes, ha="left", va="top", color=POS, fontsize=7)
axes[0].set_ylabel("Écart relatif à ETS (%)")
axes[1].legend(frameon=False, loc="lower center", bbox_to_anchor=(-0.05, 1.08), ncol=2)
save(fig, "fig2_ecart_ets_par_annee")


# ---------------------------------------------------------------- Figures 3 et 4 : graphiques en forêt
def boot(folder):
    d = pd.read_csv(D / "dependence" / folder / "bootstrap.csv")
    return d[d.level == "Overall"]


def row(d, a, b, met, scheme):
    r = d[(d.a == a) & (d.b == b) & (d.metric == met) & (d.scheme == scheme)].iloc[0]
    return 100 * r.rel_diff, 100 * r.lo, 100 * r.hi


def forest(ax, items, series, xlabel):
    for i, it in enumerate(items):
        for mk, off, hollow, f in series:
            est, lo, hi = f(it)
            col = NEG if est < 0 else POS
            ax.errorbar(est, i + off, xerr=[[est - lo], [hi - est]], fmt=mk, ms=4.5, color=col,
                        mfc="white" if hollow else col, mec=col, capsize=2, lw=1)
    ax.axvline(0, color="black", lw=0.6)
    ax.set_yticks(range(len(items)), items)
    if not ax.yaxis_inverted():
        ax.invert_yaxis()
    ax.set_xlabel(xlabel)


SIGN_LEGEND = [Patch(color=NEG, label="erreur plus faible"), Patch(color=POS, label="erreur plus forte")]
TSFM5 = ["ETS", "Chronos-2 IC", "TimesFM 3 IC", "TimesFM 2.5", "Moirai 2"]
bmed, bmean = boot("tourism"), boot("tourism_mean")
fig, axes = plt.subplots(1, 2, figsize=(W, 2.6), sharey=True)
for ax, met, lab in zip(axes, ["rmsse", "mase"], ["(a) RMSSE", "(b) MASE"]):
    forest(ax, TSFM5, [
        ("o", -0.15, True, lambda m, met=met: row(bmed, f"{MODELS[m][0]}/mint_shrink", f"{MODELS[m][0]}/none", met, "subtree")),
        ("s", 0.15, False, lambda m, met=met: row(bmean, f"{MODELS[m][1]}/mint_shrink", f"{MODELS[m][1]}/none", met, "subtree")),
    ], f"Impact de MinT sur le {lab[4:]} (%)")
    ax.set_title(lab, loc="left", fontsize=8.5)
fig.legend(handles=[Line2D([], [], marker="o", ls="", mfc="white", mec=DARK, label="Médiane (q0,5)"),
                    Line2D([], [], marker="s", ls="", color=DARK, label="Moyenne des quantiles")] + SIGN_LEGEND,
           frameon=False, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=4)
save(fig, "fig3_impact_mint_tourism")

TSFM4 = ["Chronos-2 IC", "TimesFM 3 IC", "TimesFM 2.5", "Moirai 2"]
schemes = [("iid", "Séries une à une", "o", -0.22, True), ("subtree", "États en bloc", "^", 0.0, False),
           ("crossed", "États × motifs croisés", "s", 0.22, False)]
fig, axes = plt.subplots(1, 2, figsize=(W, 2.5), sharey=True)
for ax, met, lab in zip(axes, ["mase", "rmsse"], ["(a) MASE", "(b) RMSSE"]):
    forest(ax, TSFM4, [(mk, off, hol, lambda m, met=met, sc=sc: row(bmean, f"{MODELS[m][1]}/none", "ets_clip/none", met, sc))
                       for sc, _, mk, off, hol in schemes], f"Écart relatif à ETS, {lab[4:]} (%)")
    ax.set_title(lab, loc="left", fontsize=8.5)
fig.legend(handles=[Line2D([], [], marker=mk, ls="", mfc="white" if hol else DARK, mec=DARK, color=DARK, label=n)
                    for _, n, mk, _, hol in schemes] + SIGN_LEGEND,
           frameon=False, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=5)
save(fig, "fig4_ecart_ets_bootstrap")

# ---------------------------------------------------------------- Figure 5 : M5 (rapport, section 1 decies, 3 fenêtres)
m5 = [("ETS", 5.1, 5.1, 3.3, 3.3), ("Chronos-2 IC", 168, -1.1, 37, 5.5), ("Chronos-2", 165, 3.6, 36, 6.1),
      ("TimesFM 3 IC", 141, 2.8, 32, 6.1), ("TimesFM 3", 133, 4.8, 32, 6.5), ("TimesFM 2.5", 194, 40, 36, 13.7),
      ("Moirai 2", 200, 40, 40, 14.2), ("Chronos-Bolt", 208, 44, 41, 15.3)]
fig, axes = plt.subplots(1, 2, figsize=(W, 2.9), sharey=True)
for ax, (j, k), lab, xl in zip(axes, [(1, 2), (3, 4)], ["(a)", "(b)"],
                               ["Impact de Bottom-Up sur le RMSSE du Total (%)", "Incohérence, 9 niveaux agrégés (%)"]):
    for i, r in enumerate(m5):
        for off, val, face, hatch in [(-h / 2, r[j], LIGHT, "////"), (h / 2, r[k], DARK, None)]:
            fc = NEG if (j == 1 and val < 0) else face
            ax.barh(i + off, val, h, color=fc, edgecolor="black", linewidth=0.6, hatch=hatch)
            big = abs(val) > (25 if j == 1 else 8)
            txt = fr(val, 0 if (float(val).is_integer() or (j == 1 and abs(val) >= 10)) else 1, sign=(j == 1))
            if big:
                ax.text(val / 2, i + off, txt, ha="center", va="center", fontsize=6.5,
                        color="black" if hatch else "white", bbox=WHITEBOX if hatch else None)
            else:
                ax.text(max(val, 0) + (4 if j == 1 else 0.8), i + off, txt, ha="left", va="center", fontsize=6.5,
                        color=NEG if val < 0 else "black")
    ax.axvline(0, color="black", lw=0.6)
    ax.set_xlabel(xl)
    ax.set_title(lab, loc="left", fontsize=8.5)
axes[0].set_yticks(range(len(m5)), [r[0] for r in m5])
axes[0].invert_yaxis()
fig.legend(handles=[Patch(fc=LIGHT, ec="black", hatch="////", label="Médiane (q0,5)"),
                    Patch(fc=DARK, ec="black", label="Moyenne des quantiles"),
                    Patch(fc=NEG, ec="black", label="erreur plus faible")],
           frameon=False, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3)
save(fig, "fig5_m5_mediane_moyenne")
print("figures écrites dans", OUT)

"""Figures lisibles (format 4:5, téléphone / LinkedIn) des résultats TourismLarge, 12 origines.

Lit uniquement les CSV déjà publiés dans docs/results/tourism_large/data (aucun calcul de
prévision). Écrit les PNG dans docs/results/tourism_large/figures/lisibles/.

    python scripts/make_linkedin_figures.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs/results/tourism_large/data"
OUT = ROOT / "docs/results/tourism_large/figures/lisibles"
OUT.mkdir(parents=True, exist_ok=True)

# --- style -------------------------------------------------------------------------------
for f in font_manager.findSystemFonts():
    if "Inter" in f:
        font_manager.fontManager.addfont(f)
plt.rcParams.update({
    "font.family": "Inter",
    "font.size": 12,
    "axes.edgecolor": "#c8c8c8",
    "axes.labelcolor": "#444444",
    "xtick.color": "#555555",
    "ytick.color": "#191919",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.titleweight": "semibold",
    "figure.facecolor": "#ffffff",
    "axes.facecolor": "#ffffff",
})
TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
BLUE, ORANGE, GREY = "#257de0", "#f47230", "#b4b4b4"
BLUE_LIGHT = "#a9cbf2"
SIZE = (5.4, 6.75)  # 1080 x 1350 px à 200 dpi
DPI = 200
SOURCE = "Source : TourismLarge (555 séries, 12 années de test 2005-2016), prévisions zero-shot."


def header(fig, title, subtitle):
    fig.text(0.05, 0.965, title, ha="left", va="top", fontsize=15.5, weight="bold",
             color=TEXT, wrap=True)
    n = title.count("\n") + 1
    fig.text(0.05, 0.965 - 0.047 * n - 0.012, subtitle, ha="left", va="top", fontsize=11, color=MUTED,
             linespacing=1.35)


def footer(fig, note=SOURCE):
    fig.text(0.05, 0.015, note, ha="left", va="bottom", fontsize=8.2, color=MUTED,
             linespacing=1.35)


def pct(x):
    s = f"{x * 100:+.1f}".replace(".", ",").replace("-", "−")
    return s + " %"


def save(fig, name):
    fig.savefig(OUT / name, dpi=DPI)
    plt.close(fig)
    print("écrit", OUT / name)


# --- données -----------------------------------------------------------------------------
acc = pd.read_csv(DATA / "tsfm_zoo/accuracy_by_level.csv")
ov = acc[acc.level == "Overall"]
means = ov.groupby(["model", "method"])[["mase", "rmsse"]].mean()
pw = pd.concat([pd.read_csv(DATA / "tsfm_zoo/significance/pairwise.csv"),
                pd.read_csv(DATA / "12origins/significance/pairwise.csv")])
pw = pw[pw.level == "Overall"].set_index(["a", "b", "metric"])

MODELS = [  # (clé, libellé)
    ("chronos2_in_context_clip", "Chronos-2\n(in-context)"),
    ("timesfm3_in_context_clip", "TimesFM 3\n(in-context)"),
    ("timesfm25_clip", "TimesFM 2.5"),
    ("moirai2_small_clip", "Moirai 2 small"),
]


def rel(a, b, metric):
    return pw.loc[(a, b, metric)]


# --- 1. TSFM contre ETS, MASE et RMSSE ------------------------------------------------------
fig = plt.figure(figsize=SIZE)
header(fig, "Les modèles de fondation battent\nETS en erreur absolue, pas en\nerreur quadratique",
       "Écart moyen de chaque modèle par rapport à ETS (sans\nréconciliation). À gauche du zéro : "
       "meilleur qu'ETS.")
axes = [fig.add_axes([0.32, 0.47, 0.6, 0.22]), fig.add_axes([0.32, 0.155, 0.6, 0.22])]
for ax, metric, name in zip(axes, ["mase", "rmsse"], ["MASE (erreur absolue)", "RMSSE (erreur quadratique)"]):
    ys = range(len(MODELS))[::-1]
    for y, (key, lab) in zip(ys, MODELS):
        r = rel(f"{key}/none", "ets_clip/none", metric)
        sig = r.dmb_p_holm < 0.05
        ax.barh(y, r.rel_diff * 100, height=0.55, color=BLUE if sig else BLUE_LIGHT, zorder=2)
        off = -0.25 if r.rel_diff < 0 else 0.25
        ax.text(r.rel_diff * 100 + off, y, pct(r.rel_diff), va="center",
                ha="right" if r.rel_diff < 0 else "left", fontsize=11, color=TEXT)
    ax.set_yticks(list(ys), [lab for _, lab in MODELS], fontsize=10.5)
    ax.axvline(0, color="#888888", lw=1, zorder=3)
    ax.set_xlim(-7.5, 3)
    ax.xaxis.grid(True, color=GRID, zorder=0)
    ax.set_xticks([-6, -4, -2, 0, 2], ["−6 %", "−4 %", "−2 %", "0", "+2 %"])
    ax.set_title(name, loc="left", fontsize=12, color=TEXT, pad=6)
    ax.tick_params(axis="y", length=0)
fig.text(0.05, 0.068, "■", color=BLUE, fontsize=11)
fig.text(0.09, 0.069, "écart significatif aussi d'une année sur l'autre", fontsize=9, color=TEXT)
fig.text(0.05, 0.044, "■", color=BLUE_LIGHT, fontsize=11)
fig.text(0.09, 0.045, "pas établi dans le temps (DM par blocs, Holm)", fontsize=9, color=TEXT)
footer(fig, "TourismLarge, 555 séries, 12 années de test (2005-2016). ETS = lissage exponentiel.")
save(fig, "01_tsfm_contre_ets.png")

# --- 2. Écart par année ----------------------------------------------------------------------
def by_year(model):
    s = ov[(ov.model == model) & (ov.method == "none")].set_index("origin").mase
    return s

ets = by_year("ets_clip")
years = [2016 - k for k in ets.index]
fig = plt.figure(figsize=SIZE)
header(fig, "L'avance des modèles de fondation\nfond presque à zéro après 2013",
       "Écart de MASE par rapport à ETS, chaque année de test.\nBarres : Chronos-2 in-context. "
       "Points gris : TimesFM 2.5,\nTimesFM 3 (2 variantes) et Moirai 2.")
ax = fig.add_axes([0.17, 0.18, 0.78, 0.54])
c2 = (by_year("chronos2_in_context_clip") / ets - 1) * 100
ax.bar(years, c2.values, width=0.62, color=BLUE, zorder=2, label="Chronos-2 in-context")
for m in ["timesfm3_in_context_clip", "timesfm3_univariate_clip", "timesfm25_clip", "moirai2_small_clip"]:
    g = (by_year(m) / ets - 1) * 100
    ax.scatter(years, g.values, s=22, color="#8a8a8a", edgecolor="white", linewidth=0.8, zorder=3)
ax.axhline(0, color="#888888", lw=1, zorder=3)
ax.axvspan(2013.5, 2016.5, color="#f3f3f3", zorder=0)
ax.text(2015, -10.6, "historique long\n(192-216 mois)", ha="center", fontsize=9, color=MUTED)
ax.text(2009, -10.6, "historique plus court (84-180 mois)", ha="center", fontsize=9, color=MUTED)
ax.set_ylim(-11.5, 2.5)
ax.set_yticks([-10, -8, -6, -4, -2, 0, 2], ["−10 %", "−8 %", "−6 %", "−4 %", "−2 %", "0", "+2 %"])
ax.set_xticks(years, [f"’{str(y)[2:]}" for y in years])
ax.yaxis.grid(True, color=GRID, zorder=0)
ax.tick_params(axis="x", length=0)
ax.set_ylabel("écart de MASE avec ETS (négatif = mieux)", fontsize=10)
ax.text(2004.5, 1.4, "meilleur qu'ETS ↓", fontsize=9, color=MUTED)
footer(fig, "Moyenne sur 2005-2016 : Chronos-2 −5,4 % (86 % des séries).\nL’écart va de −4,8 à −9,7 % de 2005 à 2013,\npuis de −0,3 à −1,5 % en 2014-2016.")
save(fig, "02_avance_par_annee.png")

# --- 3. Effet de MinT ------------------------------------------------------------------------
fig = plt.figure(figsize=SIZE)
header(fig, "MinT réduit l'erreur quadratique,\nmais dégrade l'erreur absolue\ndes modèles de fondation",
       "Variation due à la réconciliation MinT, par rapport aux\nprévisions de base non réconciliées.")
ax = fig.add_axes([0.32, 0.15, 0.6, 0.55])
rows = MODELS + [("ets_clip", "ETS")]
ys = list(range(len(rows)))[::-1]
h = 0.36
for y, (key, lab) in zip(ys, rows):
    for metric, dy, col in [("rmsse", h / 2, BLUE), ("mase", -h / 2, ORANGE)]:
        v = rel(f"{key}/mint_shrink", f"{key}/none", metric).rel_diff * 100
        ax.barh(y + dy, v, height=h * 0.9, color=col, zorder=2)
        ax.text(v + (0.15 if v > 0 else -0.15), y + dy, pct(v / 100), va="center",
                ha="left" if v > 0 else "right", fontsize=10, color=TEXT)
ax.set_yticks(ys, [lab for _, lab in rows], fontsize=10.5)
ax.axvline(0, color="#888888", lw=1, zorder=3)
ax.set_xlim(-3.8, 5)
ax.set_xticks([-2, 0, 2, 4], ["−2 %", "0", "+2 %", "+4 %"])
ax.xaxis.grid(True, color=GRID, zorder=0)
ax.tick_params(axis="y", length=0)
ax.text(-3.7, len(rows) - 0.35, "← MinT aide", fontsize=9, color=MUTED)
ax.text(4.9, len(rows) - 0.35, "MinT nuit →", fontsize=9, color=MUTED, ha="right")
fig.text(0.05, 0.085, "■", color=BLUE, fontsize=11)
fig.text(0.09, 0.086, "RMSSE (erreur quadratique)", fontsize=9.5, color=TEXT)
fig.text(0.52, 0.085, "■", color=ORANGE, fontsize=11)
fig.text(0.56, 0.086, "MASE (erreur absolue)", fontsize=9.5, color=TEXT)
footer(fig, "Cause probable : les modèles de fondation livrent une médiane ; MinT la recombine\n"
            "comme une moyenne. ETS (qui prévoit une moyenne) n'a presque pas de perte en MASE.")
save(fig, "03_effet_mint.png")

# --- 4. Méthodes de réconciliation (Chronos-2 in-context) -----------------------------------
METHODS = [
    ("none", "Aucune"), ("bu", "Bottom-Up"), ("td_avg_prop", "Top-Down (prop. historiques)"),
    ("td_fcst_prop", "Top-Down (prop. des prévisions)"), ("ols", "OLS"),
    ("wls_struct", "WLS (structurel)"), ("wls_var", "WLS (variances)"), ("mint_shrink", "MinT"),
]
fig = plt.figure(figsize=SIZE)
header(fig, "Avec Chronos-2, MinT est la meilleure\nréconciliation ; Top-Down historique\nest la pire",
       "RMSSE moyen (erreur quadratique, plus bas = mieux) de\nChronos-2 in-context selon la méthode.")
ax = fig.add_axes([0.45, 0.17, 0.47, 0.53])
vals = [(lab, means.loc[("chronos2_in_context_clip", m), "rmsse"], m) for m, lab in METHODS]
vals.sort(key=lambda t: -t[1])
for y, (lab, v, m) in enumerate(vals):
    col = BLUE if m == "mint_shrink" else (GREY if m != "none" else "#7a7a7a")
    ax.barh(y, v, height=0.6, color=col, zorder=2)
    ax.text(v + 0.004, y, f"{v:.3f}".replace(".", ","), va="center", fontsize=10.5, color=TEXT)
ax.set_yticks(range(len(vals)), [t[0] for t in vals], fontsize=10.5)
ax.set_xlim(0.6, 0.87)
ax.set_xticks([0.6, 0.7, 0.8], ["0,60", "0,70", "0,80"])
ax.xaxis.grid(True, color=GRID, zorder=0)
ax.tick_params(axis="y", length=0)
footer(fig, "Axe coupé à 0,60. WLS structurel fait presque aussi bien que MinT.\nTop-Down avec proportions des prévisions : +2,9 % de RMSSE "
            "par rapport à MinT\n(significatif). TourismLarge, 555 séries, 12 années de test.")
save(fig, "04_methodes_reconciliation.png")

# --- 5. Tableau récapitulatif ----------------------------------------------------------------
TAB = [("seasonal_naive_clip", "Naïf saisonnier"), ("ets_clip", "ETS")] + [
    ("chronos2_in_context_clip", "Chronos-2 in-context"),
    ("timesfm3_in_context_clip", "TimesFM 3 in-context"),
    ("timesfm3_univariate_clip", "TimesFM 3 série par série"),
    ("timesfm25_clip", "TimesFM 2.5"), ("moirai2_small_clip", "Moirai 2 small")]
inc = pd.read_csv(DATA / "tsfm_zoo/base_incoherence.csv").groupby("model").rel_incoherence.mean()
cols = [("mase", "none"), ("mase", "mint_shrink"), ("rmsse", "none"), ("rmsse", "mint_shrink")]
grid = [[means.loc[(k, m), metric] for metric, m in cols] for k, _ in TAB]
best = [round(min(r[j] for r in grid), 3) for j in range(4)]

fig = plt.figure(figsize=SIZE)
header(fig, "Chronos-2 in-context en tête,\nTimesFM 3 in-context juste derrière",
       "Erreur moyenne, plus bas = mieux. En gras : le meilleur\nde chaque colonne.")
ax = fig.add_axes([0.05, 0.13, 0.9, 0.63]); ax.axis("off")
xs = [0.0, 0.45, 0.585, 0.72, 0.855]
heads = ["Modèle", "MASE", "MASE\n+ MinT", "RMSSE", "RMSSE\n+ MinT"]
for x, t in zip(xs, heads):
    ax.text(x + (0.06 if x else 0), 0.965, t, ha="center" if x else "left", va="center",
            fontsize=10, weight="semibold", color=MUTED)
ax.plot([0, 1], [0.91, 0.91], color="#bbbbbb", lw=1)
n = len(TAB)
step = 0.83 / n
for i, ((k, lab), r) in enumerate(zip(TAB, grid)):
    y = 0.86 - i * step
    if k.startswith("chronos2"):
        ax.add_patch(plt.Rectangle((-0.01, y - step / 2 + 0.005), 1.02, step - 0.01,
                                   color="#eef4fc", zorder=0))
    ax.text(0, y, lab, va="center", fontsize=10.5, color=TEXT)
    for j, v in enumerate(r):
        ax.text(xs[j + 1] + 0.06, y, f"{v:.3f}".replace(".", ","), ha="center", va="center",
                fontsize=11, color=TEXT, weight="bold" if round(v, 3) == best[j] else "normal")
    if i < n - 1:
        ax.plot([0, 1], [y - step / 2, y - step / 2], color="#eeeeee", lw=0.8)
ax.set_xlim(-0.02, 1.02); ax.set_ylim(0, 1)
footer(fig, "MASE = erreur absolue, RMSSE = erreur quadratique, toutes deux rapportées au naïf.\n"
            "TourismLarge, 555 séries, 12 années de test (2005-2016), contexte nettoyé des pics.\n"
            f"Incohérence des prévisions de base : ETS {inc['ets_clip']:.2f}, TSFM 0,11 à 0,13.".replace("0.", "0,"))
save(fig, "05_tableau_recapitulatif.png")

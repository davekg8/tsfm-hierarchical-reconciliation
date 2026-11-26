"""Chronos-2 in context selon le regroupement des séries (configs/tourism_c2_groups.yaml).

    python scripts/run_experiment.py  --config configs/tourism_c2_groups.yaml --out-dir results/c2_groups
    python scripts/analyze_c2_groups.py --results results/c2_groups/TourismLarge \
        --out docs/results/tourism_large/data/c2_groups \
        --figures docs/results/tourism_large/figures/c2_groups

Écrit dans --out :
- summary.csv : une ligne par regroupement et par nettoyage (avec / sans) : nombre et taille des
  groupes, MASE et RMSSE (tous niveaux, moyenne des 12 origines) sans réconciliation et après
  MinT, impact de MinT (variation relative de l'erreur), incohérence des prévisions de base
  (moyenne des 7 niveaux agrégés), temps de calcul (prévision + 36 résidus, somme des origines),
  MASE de l'année de test 2014 ;
- by_year.csv : MASE, RMSSE (sans réconciliation et MinT) et incohérence par année de test ;
- by_level.csv : MASE et incohérence par niveau (moyenne des origines).

Figures (--figures), titres descriptifs sans conclusion : barres au format téléphone, lignes au
format paysage, une idée par image.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml

from tsfm_hier import data
from tsfm_hier.forecasters import series_groups

# Regroupements, du plus fin au plus large : (modèle sans le suffixe _clip, nom affiché)
GROUPINGS = [
    ("chronos2_univariate", "Série par série"),
    ("c2_ic_zone", "Par zone"),
    ("c2_ic_rand32", "Aléatoire, 32 max."),
    ("c2_ic_state", "Par État"),
    ("c2_ic_purpose", "Par motif"),
    ("c2_ic_rand128", "Aléatoire, 128 max."),
    ("chronos2_in_context", "Hiérarchie entière"),
]
REF = "ets"
WHOLE = "chronos2_in_context"
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
NEUTRAL, GREY = "#a9cdf5", "#c4c4c4"
BETTER, WORSE = "#008a17", "#d03b3c"
BETTER_BAR, WORSE_BAR = "#9ed3a6", "#f0a8a8"
LINE_COLORS = {
    "chronos2_univariate": ("#7a7a7a", "--", "o"),
    "c2_ic_zone": ("#1a9e77", "-", "s"),
    "c2_ic_rand32": ("#1a9e77", ":", "s"),
    "c2_ic_state": ("#e07b00", "-", "^"),
    "c2_ic_purpose": ("#c0398f", "-", "D"),
    "c2_ic_rand128": ("#c0398f", ":", "D"),
    "chronos2_in_context": ("#1f6fd1", "-", "v"),
}


def group_sizes(cfg, ids):
    """(nombre de groupes, taille min, taille max) de chaque regroupement."""
    out = {"chronos2_univariate": (len(ids), 1, 1), WHOLE: (1, len(ids), len(ids))}
    for m, _ in GROUPINGS:
        mk = cfg.get("model_kwargs", {})
        kw = mk.get(m, mk.get(f"{m}_clip"))
        if kw is None:
            continue
        g = series_groups(
            len(ids), ids, kw.get("group_by"), kw.get("group_size"), kw.get("group_seed", 0)
        )
        sizes = [len(x) for x in g]
        out[m] = (len(g), min(sizes), max(sizes))
    return out


def aggregated(levels):
    bottom = max(levels, key=lambda s: s.count("/"))
    return [lv for lv in levels if lv != bottom]


def _read(dirs, name):
    return pd.concat([pd.read_csv(d / name) for d in dirs], ignore_index=True)


def tables(dirs: list[Path], cfg, ids, last_year):
    acc = _read(dirs, "accuracy_by_level.csv")
    inc = _read(dirs, "base_incoherence.csv")
    secs = _read(dirs, "residuals.csv")
    agg = aggregated(list(dict.fromkeys(inc["level"])))
    inc_o = inc[inc["level"].isin(agg)].groupby(["model", "origin"])["rel_incoherence"].mean()
    ov = acc[acc["level"] == "Overall"].set_index(["model", "method", "origin"]).sort_index()
    sizes = group_sizes(cfg, ids)
    rows, years = [], []
    for base, name in [(REF, "ETS"), *GROUPINGS]:
        for clip in (True, False):
            m = f"{base}_clip" if clip else base
            if m not in ov.index.get_level_values("model"):
                continue
            none, mint = ov.xs((m, "none")), ov.xs((m, "mint_shrink"))
            n_g, s_min, s_max = sizes.get(base, (np.nan, np.nan, np.nan))
            y2014 = last_year - 2014
            rows.append(
                {
                    "grouping": name,
                    "model": m,
                    "clip": clip,
                    "n_origins": len(none),
                    "n_groups": n_g,
                    "size_min": s_min,
                    "size_max": s_max,
                    "mase_none": none["mase"].mean(),
                    "rmsse_none": none["rmsse"].mean(),
                    "mase_mint": mint["mase"].mean(),
                    "rmsse_mint": mint["rmsse"].mean(),
                    "mint_impact_mase": mint["mase"].mean() / none["mase"].mean() - 1,
                    "mint_impact_rmsse": mint["rmsse"].mean() / none["rmsse"].mean() - 1,
                    "incoherence": inc_o.loc[m].mean(),
                    "seconds": secs.loc[secs["model"] == m, "seconds"].sum(),
                    "mase_2014": none.loc[y2014, "mase"] if y2014 in none.index else np.nan,
                }
            )
            for k in none.index:
                years.append(
                    {
                        "model": m,
                        "year": last_year - k,
                        "mase_none": none.loc[k, "mase"],
                        "rmsse_none": none.loc[k, "rmsse"],
                        "mase_mint": mint.loc[k, "mase"],
                        "rmsse_mint": mint.loc[k, "rmsse"],
                        "incoherence": inc_o.loc[(m, k)],
                    }
                )
    summary = pd.DataFrame(rows)
    whole = summary[summary["model"].str.startswith(WHOLE)].set_index("clip")
    for col in ("mase_none", "rmsse_none", "rmsse_mint", "incoherence"):
        summary[f"{col}_vs_whole"] = [
            r[col] / whole.loc[r["clip"], col] - 1 if r["clip"] in whole.index else np.nan
            for _, r in summary.iterrows()
        ]
    # Sensibilité au pic de déc. 2013 : sans nettoyage / avec, mêmes années (celles du brut)
    yr = pd.DataFrame(years).set_index(["model", "year"])
    sens = []
    for _, r in summary[~summary["clip"]].iterrows():
        cm = r["model"] + "_clip"
        ys = yr.loc[r["model"]].index
        if cm not in yr.index.get_level_values("model"):
            continue
        for col in ("mase_none", "rmsse_mint", "incoherence"):
            raw_v, cl_v = yr.loc[r["model"], col], yr.loc[cm].loc[ys, col]
            sens.append(
                {
                    "grouping": r["grouping"],
                    "metric": col,
                    "years": f"{ys.min()}-{ys.max()}",
                    "raw_vs_clip": raw_v.mean() / cl_v.mean() - 1,
                    "raw_vs_clip_2014": raw_v.get(2014, np.nan) / cl_v.get(2014, np.nan) - 1,
                }
            )
    summary.attrs["sensitivity"] = pd.DataFrame(sens)
    lvl = acc[(acc["method"] == "none") & (acc["level"] != "Overall")]
    by_level = (
        lvl.groupby(["model", "level"], sort=False)["mase"]
        .mean()
        .to_frame()
        .join(inc.groupby(["model", "level"], sort=False)["rel_incoherence"].mean())
        .reset_index()
    )
    return summary, pd.DataFrame(years), by_level


# ---------------------------------------------------------------- figures


def _fmt(v, signed=True):
    s = f"{v:+.1f} %" if signed else f"{v:.1f} %"
    return s.replace(".", ",").replace("-", "−")


def _labels(sub):
    return [
        f"{r['grouping']}\n"
        + (
            ""
            if r["grouping"] == "ETS"
            else f"{int(r['n_groups'])} gr. de {int(r['size_min'])}"
            + (f" à {int(r['size_max'])}" if r["size_max"] != r["size_min"] else "")
        )
        for _, r in sub.iterrows()
    ]


def bars(sub, col, title, subtitle, path, signed, note):
    """Barres horizontales (format téléphone), chiffre centré verticalement sur sa barre."""
    vals = 100 * sub[col].to_numpy()
    fig, ax = plt.subplots(figsize=(5.4, 6.75), dpi=200)  # 1080 x 1350 px
    y = np.arange(len(vals))[::-1]
    if signed:
        colors = [BETTER_BAR if v < 0 else WORSE_BAR for v in vals]
    else:
        colors = [GREY if g == "ETS" else NEUTRAL for g in sub["grouping"]]
    ax.barh(y, vals, color=colors, height=0.62, zorder=2)
    lo, hi = min(0, vals.min()), max(0, vals.max())
    span = (hi - lo) or 1.0
    col_x = hi + 0.42 * span
    ax.set_xlim(lo - 0.06 * span, col_x + 0.02 * span)
    for yi, v in zip(y, vals):
        c = (BETTER if v < 0 else WORSE if v > 0 else INK) if signed else INK
        ax.text(
            col_x,
            yi,
            _fmt(v, signed),
            va="center",
            ha="right",
            fontsize=12.5,
            color=c,
            fontweight="bold",
        )
    ax.set_yticks(y, _labels(sub), fontsize=10.5, color=INK)
    ax.axvline(0, color=INK, lw=1, zorder=1)
    ax.xaxis.set_major_locator(plt.MaxNLocator(4))
    ax.grid(axis="x", color=GRID, lw=0.8, zorder=0)
    d = 1 if span < 5 else 0
    ax.xaxis.set_major_formatter(
        (lambda x, _: f"{x:+.{d}f} %".replace("-", "−").replace(".", ",") if x else "0")
        if signed
        else (lambda x, _: f"{x:.{d}f} %".replace(".", ","))
    )
    ax.tick_params(axis="x", labelsize=10, colors=MUTED, length=0)
    ax.tick_params(axis="y", length=0)
    for s in ("top", "right", "left", "bottom"):
        ax.spines[s].set_visible(False)
    if signed:
        ax.text(
            0.5,
            -0.075,
            "◀ erreur plus faible  ",
            transform=ax.transAxes,
            ha="right",
            va="top",
            fontsize=10.5,
            color=BETTER,
            fontweight="bold",
        )
        ax.text(
            0.5,
            -0.075,
            "  erreur plus forte ▶",
            transform=ax.transAxes,
            ha="left",
            va="top",
            fontsize=10.5,
            color=WORSE,
            fontweight="bold",
        )
    fig.text(
        0.05,
        0.965,
        title,
        fontsize=14.5,
        fontweight="bold",
        color=INK,
        ha="left",
        va="top",
        wrap=True,
    )
    fig.text(
        0.05,
        0.885 if "\n" in title else 0.92,
        subtitle,
        fontsize=10,
        color=MUTED,
        ha="left",
        va="top",
    )
    fig.text(0.05, 0.025, note, fontsize=9, color=MUTED, ha="left")
    fig.subplots_adjust(left=0.40, right=0.96, top=0.82, bottom=0.15)
    fig.savefig(path, facecolor="white")
    plt.close(fig)


def lines(years, col, title, subtitle, ylabel, path, pct=True):
    """Une ligne par regroupement, par année de test (format paysage 1600 x 900)."""
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=200)
    fig.subplots_adjust(left=0.11, right=0.72, top=0.80, bottom=0.13)
    for base, name in GROUPINGS:
        sub = years[years["model"] == f"{base}_clip"].sort_values("year")
        if sub.empty:
            continue
        color, ls, mk = LINE_COLORS[base]
        v = 100 * sub[col] if pct else sub[col]
        ax.plot(
            sub["year"],
            v,
            color=color,
            ls=ls,
            lw=1.8,
            marker=mk,
            ms=5,
            mfc=color if ls == "-" else "white",
            mew=1.3,
            label=name,
            zorder=3,
        )
    yrs = sorted(years["year"].unique())
    ax.set_xticks(yrs)
    ax.set_xlim(yrs[0] - 0.4, yrs[-1] + 0.4)
    if pct:
        lo, hi = ax.get_ylim()
        d = 1 if hi - lo < 5 else 0
        ax.yaxis.set_major_formatter(
            lambda v, _: f"{v:.{d}f} %".replace(".", ",").replace("-", "−")
        )
    else:
        d = None
    ax.grid(axis="y", color=GRID, lw=0.8, zorder=0)
    ax.tick_params(labelsize=9.5, colors=MUTED, length=0)
    for s in ("top", "right", "left", "bottom"):
        ax.spines[s].set_visible(False)
    ax.set_ylabel(ylabel, fontsize=9.5, color=MUTED)
    ax.set_xlabel("Année de test", fontsize=9.5, color=MUTED)
    ax.legend(
        loc="center left",
        bbox_to_anchor=(1.02, 0.5),
        frameon=False,
        fontsize=10,
        handlelength=2.6,
        labelspacing=0.9,
        labelcolor=INK,
    )
    fig.text(0.04, 0.96, title, fontsize=15, fontweight="bold", color=INK, ha="left", va="top")
    fig.text(0.04, 0.885, subtitle, fontsize=10.5, color=MUTED, ha="left", va="top")
    fig.savefig(path, facecolor="white")
    plt.close(fig)


def figures(summary, years, fig_dir: Path):
    fig_dir.mkdir(parents=True, exist_ok=True)
    clip = summary[summary["clip"]].reset_index(drop=True)
    c2 = clip[(clip["grouping"] != "ETS") & ~clip["model"].str.startswith(WHOLE)]
    note = "TourismLarge, 12 années de test (2005-2016), contexte nettoyé des pics."
    bars(
        clip,
        "incoherence",
        "Incohérence des prévisions de base\nselon le regroupement",
        "Écart relatif à la somme du bas, avant réconciliation,\n"
        "moyenne des 7 niveaux agrégés et des 12 années",
        fig_dir / "01_incoherence.png",
        False,
        note,
    )
    whole_note = note + "\nRéférence : Chronos-2, hiérarchie entière en une entrée."
    bars(
        c2,
        "mase_none_vs_whole",
        "MASE de Chronos-2 selon le regroupement",
        "Écart relatif à la hiérarchie entière,\nsans réconciliation, moyenne des 12 années",
        fig_dir / "02_mase_vs_hierarchie_entiere.png",
        True,
        whole_note,
    )
    bars(
        c2,
        "rmsse_mint_vs_whole",
        "RMSSE de Chronos-2 + MinT\nselon le regroupement",
        "Écart relatif à la hiérarchie entière + MinT,\nmoyenne des 12 années",
        fig_dir / "03_rmsse_mint_vs_hierarchie_entiere.png",
        True,
        whole_note,
    )
    bars(
        clip,
        "mint_impact_rmsse",
        "Impact de MinT sur le RMSSE\nselon le regroupement",
        "Variation de l'erreur après MinT, par rapport aux\nprévisions de base, moyenne des 12 années",
        fig_dir / "04_impact_mint_rmsse.png",
        True,
        note,
    )
    bars(
        clip,
        "mint_impact_mase",
        "Impact de MinT sur le MASE\nselon le regroupement",
        "Variation de l'erreur après MinT, par rapport aux\nprévisions de base, moyenne des 12 années",
        fig_dir / "05_impact_mint_mase.png",
        True,
        note,
    )
    lines(
        years,
        "incoherence",
        "Incohérence des prévisions de base de Chronos-2, par année",
        "Selon le regroupement · TourismLarge, avant réconciliation, 7 niveaux agrégés",
        "Écart relatif à la somme du bas",
        fig_dir / "07_incoherence_par_annee.png",
    )
    whole = years[years["model"] == f"{WHOLE}_clip"].set_index("year")["mase_none"]
    yv = years[years["model"].str.endswith("_clip")].copy()
    yv["mase_vs_whole"] = yv["mase_none"] / yv["year"].map(whole) - 1
    lines(
        yv,
        "mase_vs_whole",
        "MASE de Chronos-2 par année, par rapport à la hiérarchie entière",
        "Selon le regroupement · TourismLarge, sans réconciliation, contexte nettoyé",
        "Écart relatif de MASE",
        fig_dir / "08_mase_par_annee_vs_hierarchie_entiere.png",
    )
    raw = summary[~summary["clip"]].set_index("grouping")["mase_2014"]
    cl = clip.set_index("grouping")["mase_2014"]
    sens = clip[clip["grouping"].isin(raw.index)].copy()
    sens["raw_vs_clip_2014"] = [raw[g] / cl[g] - 1 for g in sens["grouping"]]
    if sens.empty:
        return
    bars(
        sens,
        "raw_vs_clip_2014",
        "MASE de l'année 2014 sans nettoyage\ndes pics, selon le regroupement",
        "Écart relatif au même modèle avec contexte nettoyé\n(pic de décembre 2013 dans le contexte)",
        fig_dir / "06_mase_2014_sans_nettoyage.png",
        True,
        "TourismLarge, année de test 2014, nettoyage des pics k = 5.",
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--results", required=True, help="dossier de résultats (TourismLarge)")
    ap.add_argument("--raw-results", default=None, help="résultats de tourism_c2_groups_raw.yaml")
    ap.add_argument("--config", default="configs/tourism_c2_groups.yaml")
    ap.add_argument("--data-dir", default="data")
    ap.add_argument("--out", required=True)
    ap.add_argument("--figures", default=None)
    ap.add_argument("--last-year", type=int, default=2016)
    a = ap.parse_args()
    with open(a.config, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    _, S_df, _ = data.load(cfg["dataset"], a.data_dir)
    dirs = [Path(a.results)] + ([Path(a.raw_results)] if a.raw_results else [])
    summary, years, by_level = tables(dirs, cfg, list(S_df.index), a.last_year)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    summary.to_csv(out / "summary.csv", index=False)
    years.to_csv(out / "by_year.csv", index=False)
    by_level.to_csv(out / "by_level.csv", index=False)
    summary.attrs["sensitivity"].to_csv(out / "sensitivity_spike.csv", index=False)
    pd.set_option("display.width", 220, "display.max_columns", 30, "display.precision", 4)
    print(summary.drop(columns=["model"]))
    print(summary.attrs["sensitivity"])
    if a.figures:
        figures(summary, years, Path(a.figures))
        print(f"figures : {a.figures}")


if __name__ == "__main__":
    main()

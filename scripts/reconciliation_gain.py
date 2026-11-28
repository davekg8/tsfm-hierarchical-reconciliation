"""Gain de la réconciliation, modèle par modèle, et tests appariés sur ce gain.

Pour chaque modèle (ETS compris, comme référence classique) : erreur des prévisions de base,
erreur après chaque méthode (BU, TD, OLS, WLS, MinT), gain relatif en %. Puis des tests sur
le gain lui-même : MinT aide-t-il un modèle de fondation plus ou moins qu'ETS ?
(voir src/tsfm_hier/recon_gain.py pour les définitions).

Sans calcul de prévision, depuis les CSV d'une ou plusieurs campagnes (tests par origine) :

    python scripts/reconciliation_gain.py \
        --acc docs/results/tourism_large/data/tsfm_zoo/accuracy_by_level.csv \
              docs/results/tourism_large/data/12origins/accuracy_by_level.csv \
        --ref ets_clip --out docs/results/tourism_large/data/recon_gain

Avec le cache des prévisions (Colab, Drive), ajoute les tests par série et par origine :

    python scripts/reconciliation_gain.py --acc ... --config configs/tourism_tsfm_zoo.yaml \
        --data-dir /content/drive/MyDrive/tsfm-hier/data \
        --cache-out-dir /content/drive/MyDrive/tsfm-hier/results/tourism_tsfm_zoo

Pour M5 : --acc results/.../M5.../accuracy_by_level.csv --ref ets (la colonne wrmsse est prise
en compte si elle existe ; les tests par série ne portent que sur MASE et RMSSE).

Écrit dans --out : gain_table.csv (niveau --level), gain_by_level.csv, gain_by_origin.csv,
gain_tests_origins.csv, et gain_tests_series.csv si --config est donné.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from tsfm_hier.recon_gain import gain_by_level, gain_by_origin, gain_table, origin_tests

DEFAULT_METHODS = [
    "bu",
    "td_avg_prop",
    "td_prop_avg",
    "td_fcst_prop",
    "ols",
    "wls_struct",
    "wls_var",
    "mint_shrink",
]


def load_acc(paths) -> pd.DataFrame:
    """Concatène plusieurs accuracy_by_level.csv ; une ligne par (modèle, méthode, origine,
    niveau), la première campagne lue gagne (les modèles communs viennent du même cache)."""
    acc = pd.concat([pd.read_csv(p) for p in paths], ignore_index=True)
    return acc.drop_duplicates(["model", "method", "origin", "level"], keep="first")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--acc", nargs="+", required=True, help="accuracy_by_level.csv")
    p.add_argument("--ref", default="ets_clip", help="modèle de référence (ETS)")
    p.add_argument("--models", nargs="*", help="défaut : tous les modèles des CSV")
    p.add_argument("--methods", nargs="*", default=DEFAULT_METHODS)
    p.add_argument("--level", default="Overall")
    p.add_argument("--base", default="none")
    p.add_argument("--n-boot", type=int, default=4000)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--out", required=True)
    p.add_argument("--config", help="config de la campagne, pour les tests par série (cache)")
    p.add_argument("--data-dir", default="data")
    p.add_argument("--cache-out-dir", default="results")
    args = p.parse_args()

    acc = load_acc(args.acc)
    models = args.models or list(dict.fromkeys(acc["model"]))
    methods = [m for m in args.methods if m in set(acc["method"])]
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    table = gain_table(acc, models, methods, args.level, args.base)
    table.to_csv(out / "gain_table.csv", index=False)
    gain_by_level(acc, models, methods, args.base).to_csv(out / "gain_by_level.csv", index=False)
    gain_by_origin(acc, models, methods, args.level, args.base).to_csv(
        out / "gain_by_origin.csv", index=False
    )
    tests = origin_tests(
        acc, models, methods, args.ref, args.level, args.base, args.n_boot, args.seed
    )
    tests.to_csv(out / "gain_tests_origins.csv", index=False)

    pd.set_option("display.width", 250, "display.max_columns", 30, "display.precision", 4)
    for metric, g in table.groupby("metric", sort=False):
        wide = g.pivot(index="model", columns="method", values="gain").reindex(models)
        wide.insert(0, "base", g[g["method"] == args.base].set_index("model")["base"])
        print(f"\n=== {metric.upper()} ({args.level}) : erreur de base et gain relatif ===")
        print(
            wide.drop(columns=args.base, errors="ignore").to_string(float_format="{:+.4f}".format)
        )
    cols = [
        "model",
        "method",
        "estimate",
        "boot_lo",
        "boot_hi",
        "share_neg",
        "t_p_holm",
        "wilcoxon_p_holm",
        "boot_p_holm",
    ]
    for (kind, metric), g in tests.groupby(["kind", "metric"], sort=False):
        print(f"\n=== Tests par origine, {kind}, {metric.upper()} (Holm) ===")
        print(g[cols].to_string(index=False))

    if args.config:
        import yaml

        from tsfm_hier.data import label
        from tsfm_hier.recon_gain import series_tests
        from tsfm_hier.significance import load_losses

        with open(args.config, encoding="utf-8") as f:
            cfg = yaml.safe_load(f)
        cmodels = [m for m in models if m in cfg["models"]]
        cmethods = [args.base, *[m for m in methods if m in cfg["reconciliation"]]]
        losses, ids, tags = load_losses(cfg, args.data_dir, args.cache_out_dir, cmethods)
        losses = {k: v for k, v in losses.items() if k[0] in cmodels}
        st = series_tests(
            losses,
            cmodels,
            cmethods[1:],
            args.ref,
            ids,
            tags,
            cfg["horizon"],
            args.level,
            args.base,
            min(args.n_boot, 2000),
            args.seed,
        )
        st.to_csv(out / "gain_tests_series.csv", index=False)
        print(f"\nTests par série écrits dans {out / 'gain_tests_series.csv'} ({label(cfg)})")


if __name__ == "__main__":
    main()

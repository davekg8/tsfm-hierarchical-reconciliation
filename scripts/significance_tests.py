"""Paired significance tests from the forecast cache of an experiment.

    python scripts/run_experiment.py   --config configs/tourism_significance.yaml
    python scripts/significance_tests.py --config configs/tourism_significance.yaml

Writes to <out-dir>/<dataset>/significance/:
  pairwise.csv      one row per pair x metric x level: metrics, relative difference,
                    Diebold-Mariano, Wilcoxon, bootstrap, Holm-adjusted p-values
  ranks.csv         mean ranks and MCB intervals per metric x level (Nemenyi / MCB)
  friedman.csv      Friedman statistic, p-value and critical difference per metric x level
  mcb_<metric>.png  MCB plot on all series
"""

import argparse
from pathlib import Path

import pandas as pd
import yaml

from tsfm_hier.data import label
from tsfm_hier.significance import load_losses, load_weights, pairwise, ranking


def parse(key: str) -> tuple[str, str]:
    model, method = key.split("/")
    return model, method


def mcb_plot(ranks: pd.DataFrame, cd: float, path: Path, title: str) -> None:
    import matplotlib.pyplot as plt

    r = ranks.sort_values("mean_rank", ascending=False).reset_index(drop=True)
    best = r["mean_rank"].min()
    fig, ax = plt.subplots(figsize=(7, 0.45 * len(r) + 1.2))
    ax.axvspan(best - cd / 2, best + cd / 2, color="0.9", zorder=0)
    for i, row in r.iterrows():
        color = "C0" if row["as_good_as_best"] else "0.45"
        ax.errorbar(row["mean_rank"], i, xerr=cd / 2, fmt="o", color=color, capsize=3)
    ax.set_yticks(range(len(r)), r["method"])
    ax.set_xlabel("Rang moyen (1 = meilleur) ± CD/2")
    ax.set_title(title)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True)
    parser.add_argument("--data-dir", default="data")
    parser.add_argument("--out-dir", default="results")
    args = parser.parse_args()
    with open(args.config, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    sig = cfg["significance"]
    alpha = sig.get("alpha", 0.05)
    pairs = [(parse(a), parse(b)) for a, b in sig["pairs"]]
    rk = sig["ranking"]
    keys = [(m, meth) for meth in rk["methods"] for m in rk["models"]]

    losses, ids, tags = load_losses(cfg, args.data_dir, args.out_dir)
    out = Path(args.out_dir) / label(cfg) / "significance"
    out.mkdir(parents=True, exist_ok=True)

    weights = load_weights(cfg, args.data_dir)
    pw = pairwise(
        losses, pairs, ids, tags, cfg["horizon"], sig.get("n_boot", 2000), cfg["seed"], weights
    )
    pw.to_csv(out / "pairwise.csv", index=False)

    ranks, infos = [], []
    for metric in ("mase", "rmsse"):
        r, info = ranking(losses, keys, ids, tags, metric, alpha)
        ranks.append(r)
        infos.append(info)
        overall = r[r["level"] == "Overall"]
        cd = info.loc[info["level"] == "Overall", "cd"].item()
        mcb_plot(
            overall, cd, out / f"mcb_{metric}.png", f"MCB, {metric.upper()}, {len(ids)} séries"
        )
    pd.concat(ranks).to_csv(out / "ranks.csv", index=False)
    pd.concat(infos).to_csv(out / "friedman.csv", index=False)

    pd.set_option("display.width", 220, "display.max_columns", 30, "display.precision", 4)
    cols = [
        "a",
        "b",
        "level",
        "rel_diff",
        "dm_p_holm",
        "dmb_p_holm",
        "wilcoxon_p_holm",
        "boot_lo",
        "boot_hi",
        "boot_p_holm",
        "share_a_better",
    ]
    for metric in ("mase", "rmsse") + (("wrmsse",) if weights is not None else ()):
        print(f"\n=== {metric.upper()} : tests appariés (p ajustées par Holm) ===")
        print(pw.loc[pw["metric"] == metric, cols].to_string(index=False))
    print("\n=== Rangs moyens, toutes séries ===")
    allr = pd.concat(ranks)
    print(allr[allr["level"] == "Overall"].to_string(index=False))
    print(pd.concat(infos).to_string(index=False))


if __name__ == "__main__":
    main()

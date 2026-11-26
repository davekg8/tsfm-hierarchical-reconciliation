"""Run an experiment from a YAML config.

    python scripts/run_experiment.py --config configs/tourism_chronos.yaml

Writes to results/<dataset>/ (for M5: results/M5_ipd<items>_s<seed>/): accuracy_by_level.csv (one row per model x method x origin x
level), base_incoherence.csv, residuals.csv (residual source and length per model and
origin) and cache/ (base forecasts and residuals, reused on the next run).
With several origins the printed tables average the metric over origins.
"""

import argparse

import pandas as pd
import yaml

from tsfm_hier.experiment import run, summary_table


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True)
    parser.add_argument("--data-dir", default="data")
    parser.add_argument("--out-dir", default="results")
    args = parser.parse_args()
    with open(args.config, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    df = run(cfg, args.data_dir, args.out_dir)
    print(f"\n{df['origin'].nunique()} forecast origin(s)")
    pd.set_option("display.width", 200, "display.max_columns", 20, "display.precision", 3)
    metrics = ("mase", "rmsse") + (("wrmsse",) if "wrmsse" in df else ())
    for metric in metrics:
        print(f"\n=== {metric.upper()} (absolute) ===")
        print(df.pivot_table(index=["model", "method"], columns="level", values=metric, sort=False))
        print(f"\n=== {metric.upper()} relative to base forecasts ===")
        print(summary_table(df, metric))


if __name__ == "__main__":
    main()

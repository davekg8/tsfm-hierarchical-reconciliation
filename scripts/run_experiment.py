"""Entry point for an experiment: dataset x models x reconciliation methods.

The forecasting and evaluation loop is still to be written (phase 1-3 of docs/research_plan.md).
"""

import argparse

import yaml


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True)
    args = parser.parse_args()
    with open(args.config, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    print("Config chargée :", cfg)
    raise NotImplementedError("Boucle de prévision / réconciliation à implémenter.")


if __name__ == "__main__":
    main()

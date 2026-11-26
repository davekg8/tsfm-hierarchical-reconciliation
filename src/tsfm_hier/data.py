"""Load hierarchical datasets as (Y_df, S, tags).

Tourism, Labour, Traffic and Wiki2 come from datasetsforecast. M5 is built by `tsfm_hier.m5`
on a stratified subset of items that keeps the 12 levels of the competition; its options
(``items_per_dept``, ``seed``, ``stores``) come from the ``dataset_kwargs`` of a config.
"""

from __future__ import annotations

from pathlib import Path

DATASETS = ("TourismLarge", "TourismSmall", "Labour", "Traffic", "Wiki2", "M5")


def load(name: str, directory: str | Path = "data", **kwargs):
    """Return Y_df (unique_id, ds, y), S_df (summing matrix) and tags (level -> ids)."""
    if name not in DATASETS:
        raise ValueError(f"Unknown dataset {name!r}; expected one of {DATASETS}")
    if name == "M5":
        from . import m5

        return m5.load(directory, **kwargs)
    if kwargs:
        raise ValueError(f"{name} takes no dataset_kwargs, got {sorted(kwargs)}")
    from datasetsforecast.hierarchical import HierarchicalData

    Y_df, S_df, tags = HierarchicalData.load(directory=str(directory), group=name)
    Y_df["ds"] = Y_df["ds"].astype("datetime64[ns]")
    return Y_df, S_df, tags


def label(cfg: dict) -> str:
    """Name of the results and cache folder of a config's dataset.

    The dataset name itself, except for M5 where the subset is part of it
    (e.g. 'M5_ipd20_s42'), so that two subsets never share a cache.
    """
    if cfg["dataset"] == "M5":
        from .m5 import subset_key

        return subset_key(**cfg.get("dataset_kwargs", {}))
    return cfg["dataset"]

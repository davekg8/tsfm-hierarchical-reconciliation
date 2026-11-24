"""Load hierarchical datasets as (Y_df, S, tags) using datasetsforecast."""

from __future__ import annotations

from pathlib import Path

DATASETS = ("TourismLarge", "TourismSmall", "Labour", "Traffic", "Wiki2")


def load(name: str, directory: str | Path = "data"):
    """Return Y_df (unique_id, ds, y), S_df (summing matrix) and tags (level -> ids)."""
    from datasetsforecast.hierarchical import HierarchicalData

    if name not in DATASETS:
        raise ValueError(f"Unknown dataset {name!r}; expected one of {DATASETS}")
    Y_df, S_df, tags = HierarchicalData.load(directory=str(directory), group=name)
    Y_df["ds"] = Y_df["ds"].astype("datetime64[ns]")
    return Y_df, S_df, tags

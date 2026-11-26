"""M5 (Walmart unit sales) as a 12-level grouped hierarchy, on a stratified subset of items.

The full M5 has 30,490 bottom series (item x store) and 42,840 series over its 12 levels. To
fit a Colab session, `load` keeps a random sample of ``items_per_dept`` items in each of the 7
departments, in all 10 stores, so every level of the official hierarchy survives:

    Level  1  Total                      1
    Level  2  State                      3
    Level  3  Store                     10
    Level  4  Category                   3
    Level  5  Department                 7
    Level  6  State/Category             9
    Level  7  State/Department          21
    Level  8  Store/Category            30
    Level  9  Store/Department          70
    Level 10  Item                       7 * items_per_dept
    Level 11  State/Item                 3 * 7 * items_per_dept
    Level 12  Store/Item (bottom)       10 * 7 * items_per_dept

With items_per_dept = 20: 140 items, 1,400 bottom series, 2,114 series in all. The upper
levels are the sums over the sampled items, not the full M5 totals, so the hierarchy is
exactly coherent.

Ids: levels are joined with "/", e.g. "CA", "CA_1/FOODS_1", "CA/FOODS_1_001",
"CA_1/FOODS_1_001". Rows follow the order of the levels above, bottom last (as S expects).

Data: the four CSV files of the M5 accuracy competition (evaluation phase, 1,969 days from
2011-01-29 to 2016-06-19, i.e. d_1 ... d_1941 plus the 28 test days d_1942 ... d_1969),
downloaded once from Nixtla's mirror of the Kaggle files. The subset is cached as an .npz.

`dollar_sales` gives unit sales x sell price per series and day, the basis of the WRMSSE
weights of the competition (dollar sales over the last 28 days of the training panel).
"""

from __future__ import annotations

import io
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

URL = "https://raw.githubusercontent.com/Nixtla/m5-forecasts/main/datasets/m5.zip"
FILES = (
    "calendar.csv",
    "sell_prices.csv",
    "sales_train_evaluation.csv",
    "sales_test_evaluation.csv",
)
KEYS = ("state_id", "store_id", "cat_id", "dept_id", "item_id")

# (level name, keys) in the official order, bottom last
LEVELS = (
    ("Total", ()),
    ("State", ("state_id",)),
    ("Store", ("store_id",)),
    ("Category", ("cat_id",)),
    ("Department", ("dept_id",)),
    ("State/Category", ("state_id", "cat_id")),
    ("State/Department", ("state_id", "dept_id")),
    ("Store/Category", ("store_id", "cat_id")),
    ("Store/Department", ("store_id", "dept_id")),
    ("Item", ("item_id",)),
    ("State/Item", ("state_id", "item_id")),
    ("Store/Item", ("store_id", "item_id")),
)

# Regex of an item id, e.g. "FOODS_1_001": the series of one item (Item, State/Item and
# Store/Item levels) form one group for the grouped in-context forecasters.
ITEM_REGEX = r"[A-Z]+_\d_\d{3}"


def download(directory: str | Path = "data") -> Path:
    """Download and extract the M5 CSV files into <directory>/m5 (once). Returns that path."""
    path = Path(directory) / "m5"
    if all((path / f).exists() for f in FILES):
        return path
    path.mkdir(parents=True, exist_ok=True)
    print(f"Downloading M5 from {URL} ...")
    with urllib.request.urlopen(URL) as r:
        payload = r.read()
    with zipfile.ZipFile(io.BytesIO(payload)) as z:
        for f in FILES:
            z.extract(f, path)
    return path


def _read_sales(path: Path) -> pd.DataFrame:
    train = pd.read_csv(path / "sales_train_evaluation.csv")
    test = pd.read_csv(path / "sales_test_evaluation.csv").drop(columns=["id"], errors="ignore")
    keys = list(KEYS)
    sales = train.drop(columns=["id"], errors="ignore").merge(
        test, on=keys, how="left", validate="1:1"
    )
    days = [c for c in sales.columns if c.startswith("d_")]
    days.sort(key=lambda c: int(c[2:]))
    return sales[keys + days]


def _sample_items(sales: pd.DataFrame, items_per_dept: int | None, seed: int) -> list[str]:
    items = sales[["dept_id", "item_id"]].drop_duplicates().sort_values(["dept_id", "item_id"])
    if items_per_dept is None:
        return list(items["item_id"])
    rng = np.random.default_rng(seed)
    out = []
    for _, g in items.groupby("dept_id", sort=True):
        k = min(items_per_dept, len(g))
        out.extend(sorted(rng.choice(g["item_id"].to_numpy(), size=k, replace=False)))
    return out


def subset_key(items_per_dept: int | None = 20, seed: int = 42, stores=None) -> str:
    """Short name of a subset, used for the cache and results folders (e.g. 'M5_ipd20_s42')."""
    key = f"M5_ipd{items_per_dept or 'all'}_s{seed}"
    if stores:
        key += "_" + "-".join(stores)
    return key


def _build(directory: Path, items_per_dept, seed, stores) -> dict:
    path = download(directory)
    sales = _read_sales(path)
    items = set(_sample_items(sales, items_per_dept, seed))
    keep = sales["item_id"].isin(items)
    if stores:
        keep &= sales["store_id"].isin(stores)
    sub = sales[keep].sort_values(["store_id", "item_id"]).reset_index(drop=True)
    days = [c for c in sub.columns if c.startswith("d_")]
    Yb = sub[days].to_numpy(dtype=np.float32)

    cal = pd.read_csv(path / "calendar.csv", usecols=["date", "wm_yr_wk"])
    dates = pd.to_datetime(cal["date"]).to_numpy()[: len(days)]
    week = cal["wm_yr_wk"].to_numpy()[: len(days)]
    prices = pd.read_csv(path / "sell_prices.csv")
    prices = prices[prices["item_id"].isin(items)]
    pw = prices.pivot_table(index=["store_id", "item_id"], columns="wm_yr_wk", values="sell_price")
    pw = pw.reindex(pd.MultiIndex.from_frame(sub[["store_id", "item_id"]]))
    pw = pw.reindex(columns=np.unique(week))
    price = pw.to_numpy(dtype=np.float32)[:, np.searchsorted(pw.columns.to_numpy(), week)]
    dollars = np.nan_to_num(Yb * price, nan=0.0)  # no price before an item's launch: 0 sales
    meta = {k: sub[k].to_numpy(dtype=str) for k in KEYS}
    return {"Yb": Yb, "dollars": dollars.astype(np.float32), "dates": dates, **meta}


def _load_subset(directory, items_per_dept, seed, stores) -> dict:
    cache = Path(directory) / "m5" / f"{subset_key(items_per_dept, seed, stores)}.npz"
    if not cache.exists():
        np.savez_compressed(
            cache.with_suffix(""), **_build(Path(directory), items_per_dept, seed, stores)
        )
    z = np.load(cache, allow_pickle=False)
    return {k: z[k] for k in z.files}


def _structure(meta: dict) -> tuple[list[str], np.ndarray, dict[str, list[str]]]:
    """Ids (all levels, bottom last), dense summing matrix S (n, m) and tags."""
    m = len(meta["item_id"])
    ids, rows, tags = [], [], {}
    for level, keys in LEVELS:
        if keys:
            labels = np.array(["/".join(parts) for parts in zip(*(meta[k] for k in keys))])
        else:
            labels = np.array(["Total"] * m)
        uniq, inv = np.unique(labels, return_inverse=True)
        if level == "Store/Item":  # keep the bottom in the row order of the data
            uniq, inv = labels, np.arange(m)
        block = np.zeros((len(uniq), m), dtype=np.float32)
        block[inv, np.arange(m)] = 1.0
        rows.append(block)
        tags[level] = [str(u) for u in uniq]
        ids.extend(str(u) for u in uniq)
    return ids, np.vstack(rows), tags


def load(
    directory: str | Path = "data",
    items_per_dept: int | None = 20,
    seed: int = 42,
    stores: list[str] | None = None,
):
    """Return Y_df (unique_id, ds, y) over all 12 levels, S_df and tags, like `data.load`.

    items_per_dept: items drawn at random (seed) in each department, all stores; None keeps
    every item (the full M5: 42,840 series, too large for the dense code paths).
    stores: optional list of stores to keep (e.g. ["CA_1", "CA_2"]); levels stay the same.
    """
    sub = _load_subset(directory, items_per_dept, seed, stores)
    ids, S, tags = _structure(sub)
    Y = S @ sub["Yb"]
    dates = pd.DatetimeIndex(sub["dates"]).astype("datetime64[ns]")
    Y_df = pd.DataFrame(
        {
            "unique_id": np.repeat(np.asarray(ids), Y.shape[1]),
            "ds": np.tile(dates.to_numpy(), Y.shape[0]),
            "y": Y.ravel().astype(float),
        }
    )
    S_df = pd.DataFrame(S, index=ids, columns=tags["Store/Item"])
    return Y_df, S_df, tags


def dollar_sales(
    directory: str | Path = "data",
    items_per_dept: int | None = 20,
    seed: int = 42,
    stores: list[str] | None = None,
) -> np.ndarray:
    """Dollar sales (n, T) for every series of `load` (same row order): units x sell price."""
    sub = _load_subset(directory, items_per_dept, seed, stores)
    _, S, _ = _structure(sub)
    return S.astype(float) @ sub["dollars"].astype(float)

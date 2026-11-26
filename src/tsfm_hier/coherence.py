"""Measures of how incoherent a set of hierarchical forecasts is."""

from __future__ import annotations

import warnings

import numpy as np


def incoherence(S: np.ndarray, y_hat: np.ndarray) -> np.ndarray:
    """Per-node gap between each forecast and the sum of its bottom-level forecasts.

    Returns an (n, h) array; bottom-level rows are zero by construction.
    """
    m = S.shape[1]
    return y_hat - S @ y_hat[-m:]


def relative_incoherence(S: np.ndarray, y_hat: np.ndarray) -> np.ndarray:
    """|gap| / |forecast| averaged over the horizon, per node (n,)."""
    gap = np.abs(incoherence(S, y_hat))
    scale = np.abs(y_hat)
    scale[scale == 0] = np.nan
    with warnings.catch_warnings():  # all-zero forecasts (intermittent series): NaN
        warnings.simplefilter("ignore", RuntimeWarning)
        return np.nanmean(gap / scale, axis=1)

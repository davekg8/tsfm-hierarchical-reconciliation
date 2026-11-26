"""Forecast accuracy metrics (point and probabilistic)."""

from __future__ import annotations

import warnings

import numpy as np


def _scale(y_train: np.ndarray, season: int, power: int) -> float:
    d = np.abs(y_train[season:] - y_train[:-season]) ** power
    s = float(np.mean(d)) if d.size else np.nan
    return s if s > 0 else np.nan


def mase(y_true: np.ndarray, y_pred: np.ndarray, y_train: np.ndarray, season: int = 1) -> float:
    return float(np.mean(np.abs(y_true - y_pred)) / _scale(y_train, season, 1))


def rmsse(y_true: np.ndarray, y_pred: np.ndarray, y_train: np.ndarray, season: int = 1) -> float:
    return float(np.sqrt(np.mean((y_true - y_pred) ** 2) / _scale(y_train, season, 2)))


def scales(
    y_train: np.ndarray, season: int = 1, trim_leading_zeros: bool = False
) -> tuple[np.ndarray, np.ndarray]:
    """MASE and RMSSE scales of every row of y_train (n, T): mean |d| and mean d^2, with
    d_t = y_t - y_{t-season}. Zero scales are returned as NaN (the series is skipped).

    trim_leading_zeros=True starts each series at its first non-zero value, as in the M5
    competition (an item that is not on sale yet does not count in its scale).
    """
    d = y_train[:, season:] - y_train[:, :-season]
    if trim_leading_zeros:
        nz = y_train != 0
        first = np.where(nz.any(axis=1), nz.argmax(axis=1), y_train.shape[1])
        keep = np.arange(season, y_train.shape[1])[None, :] - season >= first[:, None]
        d = np.where(keep, d, np.nan)
        with warnings.catch_warnings():  # rows with no non-zero value: NaN scale
            warnings.simplefilter("ignore", RuntimeWarning)
            s1, s2 = np.nanmean(np.abs(d), axis=1), np.nanmean(d**2, axis=1)
    else:
        s1, s2 = np.mean(np.abs(d), axis=1), np.mean(d**2, axis=1)
    s1 = np.where(s1 > 0, s1, np.nan)
    s2 = np.where(s2 > 0, s2, np.nan)
    return s1, s2


def crps_samples(y_true: np.ndarray, samples: np.ndarray) -> float:
    """Sample-based CRPS. samples: (n_samples, h), y_true: (h,)."""
    term1 = np.mean(np.abs(samples - y_true[None, :]), axis=0)
    term2 = 0.5 * np.mean(np.abs(samples[:, None, :] - samples[None, :, :]), axis=(0, 1))
    return float(np.mean(term1 - term2))

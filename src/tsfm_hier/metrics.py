"""Forecast accuracy metrics (point and probabilistic)."""

from __future__ import annotations

import numpy as np


def _scale(y_train: np.ndarray, season: int, power: int) -> float:
    d = np.abs(y_train[season:] - y_train[:-season]) ** power
    s = float(np.mean(d)) if d.size else np.nan
    return s if s > 0 else np.nan


def mase(y_true: np.ndarray, y_pred: np.ndarray, y_train: np.ndarray, season: int = 1) -> float:
    return float(np.mean(np.abs(y_true - y_pred)) / _scale(y_train, season, 1))


def rmsse(y_true: np.ndarray, y_pred: np.ndarray, y_train: np.ndarray, season: int = 1) -> float:
    return float(np.sqrt(np.mean((y_true - y_pred) ** 2) / _scale(y_train, season, 2)))


def crps_samples(y_true: np.ndarray, samples: np.ndarray) -> float:
    """Sample-based CRPS. samples: (n_samples, h), y_true: (h,)."""
    term1 = np.mean(np.abs(samples - y_true[None, :]), axis=0)
    term2 = 0.5 * np.mean(np.abs(samples[:, None, :] - samples[None, :, :]), axis=(0, 1))
    return float(np.mean(term1 - term2))

"""Reference implementations of linear forecast reconciliation.

All methods return the reconciled forecasts  y_tilde = S @ G @ y_hat, with
G = (S' W^-1 S)^-1 S' W^-1 for the trace-minimisation family (OLS, WLS, MinT).

Shapes
------
S      : (n, m)  summing matrix, n = all series, m = bottom-level series
y_hat  : (n, h)  base forecasts, rows ordered like S
resid  : (n, T)  in-sample one-step residuals (needed by WLS-var and MinT)
"""

from __future__ import annotations

import numpy as np


def _projection(S: np.ndarray, W: np.ndarray) -> np.ndarray:
    """Return G for the generalised least-squares projection with weight W."""
    W_inv = np.linalg.pinv(W)
    StWi = S.T @ W_inv
    return np.linalg.solve(StWi @ S, StWi)


def bottom_up(S: np.ndarray, y_hat: np.ndarray) -> np.ndarray:
    m = S.shape[1]
    return S @ y_hat[-m:]


def ols(S: np.ndarray, y_hat: np.ndarray) -> np.ndarray:
    return S @ _projection(S, np.eye(S.shape[0])) @ y_hat


def wls_struct(S: np.ndarray, y_hat: np.ndarray) -> np.ndarray:
    """WLS with structural scaling: weight = number of bottom series under each node."""
    return S @ _projection(S, np.diag(S.sum(axis=1))) @ y_hat


def wls_var(S: np.ndarray, y_hat: np.ndarray, resid: np.ndarray) -> np.ndarray:
    """WLS with weights equal to in-sample residual variances."""
    return S @ _projection(S, np.diag(np.nanvar(resid, axis=1))) @ y_hat


def shrinkage_covariance(resid: np.ndarray) -> np.ndarray:
    """Schäfer–Strimmer shrinkage of the residual covariance toward its diagonal."""
    r = resid - np.nanmean(resid, axis=1, keepdims=True)
    T = r.shape[1]
    W = (r @ r.T) / T
    sd = np.sqrt(np.diag(W))
    sd[sd == 0] = 1.0
    z = r / sd[:, None]
    corr = (z @ z.T) / T
    # Variance of the sample correlations
    zz = z[:, None, :] * z[None, :, :]
    var_corr = T / (T - 1) ** 3 * ((zz - corr[:, :, None]) ** 2).sum(axis=2)
    off = ~np.eye(len(corr), dtype=bool)
    lam = var_corr[off].sum() / max((corr[off] ** 2).sum(), 1e-12)
    lam = float(np.clip(lam, 0.0, 1.0))
    return lam * np.diag(np.diag(W)) + (1 - lam) * W


def mint_shrink(S: np.ndarray, y_hat: np.ndarray, resid: np.ndarray) -> np.ndarray:
    return S @ _projection(S, shrinkage_covariance(resid)) @ y_hat


METHODS = {
    "bu": bottom_up,
    "ols": ols,
    "wls_struct": wls_struct,
    "wls_var": wls_var,
    "mint_shrink": mint_shrink,
}

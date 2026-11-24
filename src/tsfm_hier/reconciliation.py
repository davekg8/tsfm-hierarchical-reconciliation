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
    """WLS with weights equal to the in-sample mean squared residuals (uncentred, as in MinT)."""
    return S @ _projection(S, np.diag(np.nanmean(resid**2, axis=1))) @ y_hat


def shrinkage_covariance(resid: np.ndarray, centred: bool = False) -> np.ndarray:
    """Schäfer–Strimmer shrinkage of the residual covariance toward its diagonal.

    centred=False (default): as in Wickramasuriya et al. (2019) and `shrink.estim` from the
    R package `hts`, residuals are not centred, W = e e' / T.
    centred=True: centred sample covariance (ddof=1) and the original Schäfer–Strimmer
    lambda, which is what Nixtla's `hierarchicalforecast` computes.
    """
    if centred:
        T = resid.shape[1]
        cov = np.cov(resid)
        xs = (resid - resid.mean(axis=1, keepdims=True)) / resid.std(axis=1, keepdims=True)
        w = xs[:, None, :] * xs[None, :, :]
        wbar = w.mean(axis=2)
        var_r = T / (T - 1) ** 3 * ((w - wbar[..., None]) ** 2).sum(axis=2)
        r = wbar * T / (T - 1)
        off = ~np.eye(len(cov), dtype=bool)
        lam = float(np.clip(var_r[off].sum() / max((r[off] ** 2).sum(), 1e-12), 0.0, 1.0))
        return lam * np.diag(np.diag(cov)) + (1 - lam) * cov

    x = resid.T  # (T, n)
    T = x.shape[0]
    covm = (x.T @ x) / T
    tar = np.diag(np.diag(covm))
    sd = np.sqrt(np.diag(covm))
    sd[sd == 0] = 1.0
    xs = x / sd
    corm = np.corrcoef(xs, rowvar=False)
    xs2 = xs**2
    v = (xs2.T @ xs2 - (xs.T @ xs) ** 2 / T) / (T * (T - 1))
    np.fill_diagonal(v, 0.0)
    d = (corm - np.eye(len(corm))) ** 2
    lam = float(np.clip(v.sum() / max(d.sum(), 1e-12), 0.0, 1.0))
    return lam * tar + (1 - lam) * covm


def mint_shrink(
    S: np.ndarray, y_hat: np.ndarray, resid: np.ndarray, centred: bool = False
) -> np.ndarray:
    return S @ _projection(S, shrinkage_covariance(resid, centred=centred)) @ y_hat


METHODS = {
    "bu": bottom_up,
    "ols": ols,
    "wls_struct": wls_struct,
    "wls_var": wls_var,
    "mint_shrink": mint_shrink,
}

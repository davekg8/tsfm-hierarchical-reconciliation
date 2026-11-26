"""Reference implementations of linear forecast reconciliation.

All methods return the reconciled forecasts  y_tilde = S @ G @ y_hat, with
G = (S' W^-1 S)^-1 S' W^-1 for the trace-minimisation family (OLS, WLS, MinT).

Top-down methods (`TD_METHODS`) only use the base forecast of the total and split it between
the bottom series, so G has a single non-zero column:

- ``td_avg_prop``  : average historical proportions, p_j = mean_t(y_jt / y_t)  (Gross & Sohl A)
- ``td_prop_avg``  : proportions of the historical averages, p_j = sum_t y_jt / sum_t y_t  (F)
- ``td_fcst_prop`` : forecast proportions (Athanasopoulos, Ahmed & Hyndman, 2009): going down a
  chain of nested levels, each node gets its parent's top-down forecast times its own base
  forecast's share among its siblings, horizon by horizon.

Historical proportions come from the training panel only. Forecast proportions need a tree;
for a grouped structure (e.g. TourismLarge: geography x purpose) `nested_levels` picks one
chain of nested levels, by default the first one in the order of the tags.

Large hierarchies (`LOWRANK_METHODS`)
-------------------------------------
The same OLS / WLS / MinT forecasts, computed without any n x n matrix, for hierarchies such
as M5 where n is in the thousands. With S = [A; I_m] (aggregates first, bottom last) and the
constraint matrix C = [I_{n-m}, -A] (C y = 0 for coherent y), the projection above is also

    y_tilde = y_hat - W C' (C W C')^{-1} C y_hat          (Wickramasuriya et al., 2019)

and every W used here is a diagonal plus a low-rank term, W = diag(d) + U U':
OLS d = 1; WLS-struct d = number of bottom series under each node; WLS-var d = mean squared
residuals; MinT-shrink d = lambda * diag(e e' / T), U = sqrt((1 - lambda) / T) e (n, T).
Only C W C' ((n-m) x (n-m)) is formed and solved; A is used as a sparse matrix, and the
shrinkage intensity lambda is computed from T x T Gram matrices. Results equal the dense
functions up to rounding (tests/test_reconciliation.py).

Intermittent series (zero residuals over the whole window) have d = 0, which makes W
singular. The dense functions use a pseudo-inverse; the low-rank ones floor d at
1e-8 * mean(d > 0), so such a series is all but left unchanged. Series with a constant
residual are left out of the correlation sums of lambda instead of turning it into NaN.

Shapes
------
S      : (n, m)  summing matrix, n = all series, m = bottom-level series
y_hat  : (n, h)  base forecasts, rows ordered like S
resid  : (n, T)  in-sample one-step residuals (needed by WLS-var and MinT)
"""

from __future__ import annotations

from itertools import pairwise

import numpy as np
from scipy import linalg, sparse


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


def _total_row(S: np.ndarray) -> int:
    rows = np.flatnonzero(S.sum(axis=1) == S.shape[1])
    if len(rows) == 0:
        raise ValueError("top-down needs a total series (a row of S equal to one everywhere)")
    return int(rows[0])


def _split_total(S: np.ndarray, y_hat: np.ndarray, p: np.ndarray) -> np.ndarray:
    return S @ (p[:, None] * y_hat[_total_row(S)][None, :])


def td_avg_prop(S: np.ndarray, y_hat: np.ndarray, y_train: np.ndarray) -> np.ndarray:
    """Top-down with average historical proportions, mean_t(y_jt / y_t) over the training panel.

    Periods where the total is zero are skipped. The proportions sum to one by construction.
    """
    m = S.shape[1]
    tot = y_train[_total_row(S)]
    ok = tot != 0
    p = (y_train[-m:, ok] / tot[ok]).mean(axis=1)
    return _split_total(S, y_hat, p)


def td_prop_avg(S: np.ndarray, y_hat: np.ndarray, y_train: np.ndarray) -> np.ndarray:
    """Top-down with proportions of the historical averages, sum_t y_jt / sum_t y_t."""
    m = S.shape[1]
    p = y_train[-m:].sum(axis=1) / y_train[_total_row(S)].sum()
    return _split_total(S, y_hat, p)


def nested_levels(S: np.ndarray, levels: list[np.ndarray]) -> list[np.ndarray]:
    """A chain of nested levels (row indices of S) from the total down to the bottom series.

    `levels` lists candidate levels (row indices), top first. A level is kept when it
    partitions the bottom series and each of its nodes lies inside one node of the last kept
    level. The chain always starts at the total and ends at the bottom level of S (its last m
    rows). For a strict hierarchy all levels are kept; for a grouped structure the result is
    one of its trees, the one that follows the order of `levels`.
    """
    n, m = S.shape
    B = S.astype(bool)
    bottom = np.arange(n - m, n)
    chain = [np.array([_total_row(S)])]
    for lev in [*levels, bottom]:
        lev = np.asarray(lev)
        if len(lev) <= len(chain[-1]):
            continue
        if not np.array_equal(B[lev].sum(axis=0), np.ones(m)):
            continue  # not a partition of the bottom series
        inside = (B[lev][:, None, :] <= B[chain[-1]][None, :, :]).all(axis=2)
        if (inside.sum(axis=1) == 1).all():
            chain.append(lev)
    if not np.array_equal(np.sort(chain[-1]), bottom):
        raise ValueError("the bottom level of S is not nested in the chain")
    return chain


def td_fcst_prop(S: np.ndarray, y_hat: np.ndarray, chain: list[np.ndarray]) -> np.ndarray:
    """Top-down with forecast proportions along `chain` (see `nested_levels`).

    Matches hierarchicalforecast's TopDown("forecast_proportions") for non-negative base
    forecasts. Negative base forecasts are set to zero before taking shares (a negative share
    has no meaning); siblings whose forecasts are all zero share their parent equally.
    """
    n, m = S.shape
    B = S.astype(bool)
    top = np.zeros((n, y_hat.shape[1]))
    top[chain[0]] = y_hat[chain[0]]
    for parents, children in pairwise(chain):
        inside = (B[children][:, None, :] <= B[parents][None, :, :]).all(axis=2)
        parent_of = parents[inside.argmax(axis=1)]
        pos = np.clip(y_hat[children], 0.0, None)
        for p in parents:
            kids = children[parent_of == p]
            share = pos[parent_of == p]
            tot = share.sum(axis=0)
            share = np.where(tot > 0, share / np.where(tot > 0, tot, 1.0), 1.0 / len(kids))
            top[kids] = share * top[p]
    return S @ top[n - m :]


# ----------------------------------------------------------------------------- low rank
def _aggregation(S: np.ndarray) -> sparse.csr_matrix:
    """A in S = [A; I_m] (the aggregation rows), as a sparse matrix."""
    n, m = S.shape
    if not np.array_equal(S[n - m :], np.eye(m)):
        raise ValueError("the last m rows of S must be the identity (bottom series last)")
    return sparse.csr_matrix(S[: n - m])


def project_lowrank(
    S: np.ndarray, y_hat: np.ndarray, d: np.ndarray, U: np.ndarray | None = None
) -> np.ndarray:
    """y_hat - W C' (C W C')^{-1} C y_hat with W = diag(d) + U U' (see the module docstring)."""
    A = _aggregation(S)
    k = A.shape[0]
    d = np.asarray(d, dtype=float)
    pos = d[d > 0]
    d = np.maximum(d, 1e-8 * (pos.mean() if pos.size else 1.0))
    Cy = y_hat[:k] - A @ y_hat[k:]
    CWC = (A.multiply(d[k:][None, :]) @ A.T).toarray()
    CWC[np.diag_indices(k)] += d[:k]
    if U is not None:
        CU = U[:k] - A @ U[k:]
        CWC += CU @ CU.T
    try:
        X = linalg.solve(CWC, Cy, assume_a="pos")
    except (linalg.LinAlgError, ValueError):
        X = linalg.lstsq(CWC, Cy)[0]
    corr = d[:, None] * np.vstack([X, -(A.T @ X)])
    if U is not None:
        corr += U @ (CU.T @ X)
    return y_hat - corr


def shrinkage_lowrank(resid: np.ndarray) -> tuple[np.ndarray, np.ndarray, float]:
    """(d, U, lambda) with diag(d) + U U' = `shrinkage_covariance(resid)` (uncentred version).

    Uses only (T, T) Gram matrices, so the memory is O(n T + T^2) instead of O(n^2).
    """
    x = resid.T.astype(float)  # (T, n)
    T = x.shape[0]
    var = (x**2).mean(axis=0)
    sd = np.sqrt(var)
    xs = x / np.where(sd > 0, sd, 1.0)
    # centred correlations, as np.corrcoef in the dense version (constant columns left out)
    zc = xs - xs.mean(axis=0)
    norm = np.sqrt((zc**2).sum(axis=0))
    ok = norm > 1e-12 * np.maximum(1.0, np.abs(xs).max(axis=0))
    zc = np.where(ok, zc / np.where(ok, norm, 1.0), 0.0)
    G = zc @ zc.T
    d_sum = (G**2).sum() - ok.sum()  # sum over i != j of corr_ij^2
    xs2 = xs**2
    s1 = (xs2.sum(axis=1) ** 2).sum() - (xs2**2).sum()  # sum_{i != j} (xs2' xs2)_ij
    H = xs @ xs.T
    s2 = (H**2).sum() - (xs2.sum(axis=0) ** 2).sum()  # sum_{i != j} (xs' xs)_ij^2
    v_sum = (s1 - s2 / T) / (T * (T - 1))
    lam = float(np.clip(v_sum / max(d_sum, 1e-12), 0.0, 1.0))
    return lam * var, np.sqrt((1 - lam) / T) * x.T, lam


def ols_lowrank(S: np.ndarray, y_hat: np.ndarray) -> np.ndarray:
    return project_lowrank(S, y_hat, np.ones(S.shape[0]))


def wls_struct_lowrank(S: np.ndarray, y_hat: np.ndarray) -> np.ndarray:
    return project_lowrank(S, y_hat, S.sum(axis=1))


def wls_var_lowrank(S: np.ndarray, y_hat: np.ndarray, resid: np.ndarray) -> np.ndarray:
    return project_lowrank(S, y_hat, np.nanmean(resid**2, axis=1))


def mint_shrink_lowrank(S: np.ndarray, y_hat: np.ndarray, resid: np.ndarray) -> np.ndarray:
    d, U, _ = shrinkage_lowrank(resid)
    return project_lowrank(S, y_hat, d, U)


LOWRANK_METHODS = {
    "bu": bottom_up,
    "ols": ols_lowrank,
    "wls_struct": wls_struct_lowrank,
    "wls_var": wls_var_lowrank,
    "mint_shrink": mint_shrink_lowrank,
}

TD_METHODS = {
    "td_avg_prop": td_avg_prop,
    "td_prop_avg": td_prop_avg,
    "td_fcst_prop": td_fcst_prop,
}

METHODS = {
    "bu": bottom_up,
    "ols": ols,
    "wls_struct": wls_struct,
    "wls_var": wls_var,
    "mint_shrink": mint_shrink,
}

"""Minimum description length costs (paper Section 4.2, Eq. 10).

<X; F> = <F> + <X | F>: model cost (bits to store the non-zero parameters)
plus data cost (negative log-likelihood of the residual under a Gaussian).
"""
from __future__ import annotations

import math

import numpy as np

FLOAT_COST = 32.0
TOL = 1e-3


def log_star(n: float) -> float:
    """Universal code length for integers (Rissanen): log2(c) + log2 n + log2 log2 n + ..."""
    cost = math.log2(2.865064)
    x = float(n)
    while x > 1.0:
        x = math.log2(x)
        if x <= 0:
            break
        cost += x
    return cost


def array_cost(arr: np.ndarray, dims=None) -> float:
    """|arr| * (sum log2 dims + c_F) + log*|arr|, with |arr| = number of non-zeros."""
    arr = np.asarray(arr)
    nnz = int(np.count_nonzero(np.abs(arr) > TOL))
    if nnz == 0:
        return 0.0
    dims = arr.shape if dims is None else dims
    index_bits = sum(math.log2(max(d, 2)) for d in dims)
    return nnz * (index_bits + FLOAT_COST) + log_star(nnz)


def data_cost(X: np.ndarray, X_hat: np.ndarray) -> float:
    """-sum log2 N(x - x_hat | mu, sigma), mu/sigma estimated from the residual."""
    diff = (np.asarray(X) - np.asarray(X_hat)).ravel()
    diff = diff[np.isfinite(diff)]
    if diff.size == 0:
        return 0.0
    mu, sigma = diff.mean(), max(diff.std(), 1e-6)
    z = (diff - mu) / sigma
    logp = -0.5 * z ** 2 - math.log(sigma * math.sqrt(2 * math.pi))
    logp = np.maximum(logp, math.log(1e-10))
    return float(-logp.sum() / math.log(2))


def sparsify(R: np.ndarray, n_total: int, max_frac: float = 0.05) -> np.ndarray:
    """Keep the residual entries whose explicit encoding lowers the total MDL cost.

    Candidate outliers are taken in order of |R|; for m kept entries the cost is
    m * (index bits + c_F) + log* m + Gaussian cost of the remaining residual.
    ``n_total`` is the stream length used for the time-index bits (paper: log n).
    """
    flat = R.ravel()
    N = flat.size
    order = np.argsort(-np.abs(flat))
    m_max = int(max_frac * N)
    if m_max == 0:
        return np.zeros_like(R)
    sq = flat[order] ** 2
    total = float((flat ** 2).sum())
    index_bits = math.log2(max(n_total, 2)) + sum(math.log2(max(d, 2)) for d in R.shape[1:])
    ms = np.arange(m_max + 1)
    remaining = np.maximum(total - np.concatenate([[0.0], np.cumsum(sq[:m_max])]), 1e-12)
    sigma2 = np.maximum(remaining / N, 1e-12)
    data_bits = 0.5 * N * np.log2(2 * math.pi * math.e * sigma2)
    model_bits = ms * (index_bits + FLOAT_COST) + np.array([log_star(m) if m else 0.0 for m in ms])
    m_best = int(np.argmin(data_bits + model_bits))
    Xo = np.zeros(N)
    if m_best:
        idx = order[:m_best]
        Xo[idx] = flat[idx]
    return Xo.reshape(R.shape)

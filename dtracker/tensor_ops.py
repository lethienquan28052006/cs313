"""Tensor helpers used for initialisation and the seasonal/trend factor updates.

Tensors are time-first: (T, K, L).
"""
from __future__ import annotations

import numpy as np

EPS = 1e-9


def reconstruct_trend(core: np.ndarray, Wkey: np.ndarray, Wloc: np.ndarray) -> np.ndarray:
    """X_d = W_core x_key W_key x_loc W_loc  (Eq. 2). core (T, dk, dl)."""
    return np.einsum("tij,iu,jv->tuv", core, Wkey, Wloc, optimize=True)


def reconstruct_cp(Stime: np.ndarray, Skey: np.ndarray, Sloc: np.ndarray) -> np.ndarray:
    """X_s = sum_r S_time[:, r] o S_key[r] o S_loc[r]  (Eq. 4). Stime (T, ds)."""
    return np.einsum("tr,ru,rv->tuv", Stime, Skey, Sloc, optimize=True)


def moving_average(X: np.ndarray, window: int) -> np.ndarray:
    """Centred moving average along time with reflected edges (2xMA for even windows)."""
    if window <= 1:
        return X.copy()
    kernel = np.ones(window) / window
    if window % 2 == 0:
        kernel = np.convolve(kernel, [0.5, 0.5])
    pad = len(kernel) // 2
    Xp = np.concatenate([X[pad:0:-1], X, X[-2:-pad - 2:-1]], axis=0)
    flat = Xp.reshape(Xp.shape[0], -1)
    sm = np.apply_along_axis(lambda s: np.convolve(s, kernel, mode="valid"), 0, flat)
    return sm.reshape((-1,) + X.shape[1:])[: X.shape[0]]


def decompose(X: np.ndarray, period: int, t0: int = 0):
    """Classical additive decomposition (stand-in for STL in the paper's initialisation).

    Returns trend (T, K, L), phase pattern (period, K, L) with zero mean over
    phases, and the residual.  Phase of row t is ``(t0 + t) % period``.
    """
    trend = moving_average(X, max(period, 3))
    detr = X - trend
    phases = (t0 + np.arange(X.shape[0])) % period
    pattern = np.zeros((period,) + X.shape[1:])
    for p in range(period):
        sel = detr[phases == p]
        if len(sel):
            pattern[p] = sel.mean(axis=0)
    pattern -= pattern.mean(axis=0, keepdims=True)
    resid = detr - pattern[phases]
    return trend, pattern, resid


def _svd_factor(unfolded: np.ndarray, rank: int) -> np.ndarray:
    u, _, _ = np.linalg.svd(unfolded, full_matrices=False)
    f = np.zeros((unfolded.shape[0], rank))
    r = min(rank, u.shape[1])
    f[:, :r] = u[:, :r]
    return f


def cp_als(T: np.ndarray, rank: int, n_iter: int = 30, init=None):
    """CP/PARAFAC by alternating least squares (Kolda & Bader 2009; paper Eq. 8).

    T: (P, K, L).  Returns factors (P, r), (r, K), (r, L).
    """
    P, K, L = T.shape
    if init is not None:
        A, B, C = init[0].copy(), init[1].T.copy(), init[2].T.copy()
    else:
        A = _svd_factor(T.reshape(P, -1), rank)
        B = _svd_factor(T.transpose(1, 0, 2).reshape(K, -1), rank)
        C = _svd_factor(T.transpose(2, 0, 1).reshape(L, -1), rank)
        B[B == 0] = 1.0 / np.sqrt(K)
        C[C == 0] = 1.0 / np.sqrt(L)
    for _ in range(n_iter):
        A = np.einsum("puv,ur,vr->pr", T, B, C) @ np.linalg.pinv((B.T @ B) * (C.T @ C))
        B = np.einsum("puv,pr,vr->ur", T, A, C) @ np.linalg.pinv((A.T @ A) * (C.T @ C))
        C = np.einsum("puv,pr,ur->vr", T, A, B) @ np.linalg.pinv((A.T @ A) * (B.T @ B))
    # move scale into the time factor; key/loc rows have unit norm
    nb = np.linalg.norm(B, axis=0) + EPS
    nc = np.linalg.norm(C, axis=0) + EPS
    return A * nb * nc, (B / nb).T, (C / nc).T


def mu_update_factors(Xd: np.ndarray, core: np.ndarray, Wkey: np.ndarray, Wloc: np.ndarray,
                      n_inner: int = 1, update_key: bool = True, update_loc: bool = True):
    """Multiplicative updates for non-negative W_key / W_loc (Kim & Choi 2007; paper Eq. 6-7).

    W <- W * max(eps, X_(mode) G^T) / max(eps, W G G^T), G = unfold(core x_other W_other).
    """
    Wkey, Wloc = Wkey.copy(), Wloc.copy()
    for _ in range(n_inner):
        if update_key:
            G = np.einsum("tij,jv->itv", core, Wloc, optimize=True)  # (dk, T, l)
            Pm = np.maximum(EPS, np.einsum("itv,tuv->iu", G, Xd, optimize=True))
            GG = np.einsum("itv,atv->ia", G, G, optimize=True)
            Qm = np.maximum(EPS, GG @ Wkey)
            Wkey *= Pm / Qm
        if update_loc:
            G = np.einsum("tij,iu->jtu", core, Wkey, optimize=True)  # (dl, T, k)
            Pm = np.maximum(EPS, np.einsum("jtu,tuv->jv", G, Xd, optimize=True))
            GG = np.einsum("jtu,btu->jb", G, G, optimize=True)
            Qm = np.maximum(EPS, GG @ Wloc)
            Wloc *= Pm / Qm
    return Wkey, Wloc


def kmeans_membership(profiles: np.ndarray, r: int, n_iter: int = 50) -> np.ndarray:
    """Soft one-hot membership (r, N) from k-means on row profiles (N, F), farthest-point init."""
    N = profiles.shape[0]
    P = profiles / (np.linalg.norm(profiles, axis=1, keepdims=True) + EPS)
    r = min(r, N)
    centers = [P[np.argmax(np.linalg.norm(P - P.mean(0), axis=1))]]
    for _ in range(1, r):
        d = np.min([np.linalg.norm(P - c, axis=1) for c in centers], axis=0)
        centers.append(P[np.argmax(d)])
    C = np.array(centers)
    for _ in range(n_iter):
        lab = np.argmin(((P[:, None] - C[None]) ** 2).sum(-1), axis=1)
        for c in range(r):
            if np.any(lab == c):
                C[c] = P[lab == c].mean(0)
    M = np.full((r, N), 0.05)
    M[lab, np.arange(N)] = 1.0
    return M


def ntd(X: np.ndarray, dk: int, dl: int, n_iter: int = 200):
    """Non-negative Tucker decomposition with a full time mode (Kim & Choi 2007).

    X (T, K, L) >= 0  ->  core (T, dk, dl), Wkey (dk, K), Wloc (dl, L).
    Rows of Wkey / Wloc are scaled to max 1 and the scale moved into the core.
    """
    X = np.maximum(X, 0.0)
    T, K, L = X.shape
    # k-means memberships give a near-hard grouping, which keeps the latent
    # series interpretable (one group of keywords / locations each)
    Wkey = np.full((dk, K), 0.05)
    Wkey[: min(dk, K)] = kmeans_membership(X.transpose(1, 0, 2).reshape(K, -1), dk)
    Wloc = np.full((dl, L), 0.05)
    Wloc[: min(dl, L)] = kmeans_membership(X.transpose(2, 0, 1).reshape(L, -1), dl)
    core = np.maximum(EPS, np.einsum("tuv,iu,jv->tij", X, np.linalg.pinv(Wkey).T,
                                     np.linalg.pinv(Wloc).T)) + 0.01
    for _ in range(n_iter):
        num = np.einsum("tuv,iu,jv->tij", X, Wkey, Wloc, optimize=True)
        den = np.einsum("tab,ai,bj->tij", core, Wkey @ Wkey.T, Wloc @ Wloc.T, optimize=True)
        core *= np.maximum(EPS, num) / np.maximum(EPS, den)
        Wkey, Wloc = mu_update_factors(X, core, Wkey, Wloc)
    sk = Wkey.max(axis=1) + EPS
    sl = Wloc.max(axis=1) + EPS
    return core * sk[None, :, None] * sl[None, None, :], Wkey / sk[:, None], Wloc / sl[:, None]

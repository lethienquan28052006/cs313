"""Reaction-diffusion system of D-Tracker (paper Eq. 3).

For latent keyword group i and latent location group j:

    dw_ij/dt = a_ij * w_ij + sum_j' d_ijj' * max(0, w_ij' - w_ij)

``d_ijj'`` is how strongly interest flows from location group j' into j.
Following the authors' reference code, flow only goes from a higher level to
a lower one (the ``max(0, .)``); the paper writes ``(w_ij' - w_ij)``.

All functions are batched over a leading axis ``B`` so the finite-difference
Jacobian used by the Levenberg-Marquardt step costs one simulation instead of
one per parameter.

Shapes: ``w`` (B, dk, dl), ``A`` (B, dk, dl), ``D`` (B, dk, dl, dl) with
``D[b, i, j, j']`` = flow from j' into j.
"""
from __future__ import annotations

import numpy as np

W_MAX = 1e3  # keeps exploding growth finite; such fits are rejected by MDL anyway


def rhs(w: np.ndarray, A: np.ndarray, D: np.ndarray) -> np.ndarray:
    gap = w[..., None, :] - w[..., :, None]  # [.., j, j'] = w_j' - w_j
    return A * w + np.einsum("...jk,...jk->...j", D, np.maximum(gap, 0.0))


def simulate(w0: np.ndarray, A: np.ndarray, D: np.ndarray, length: int,
             substeps: int = 2) -> np.ndarray:
    """Integrate with classic RK4 on a unit time grid.

    Accepts unbatched (dk, dl) inputs or batched (B, dk, dl) ones.
    Returns (length, dk, dl) or (B, length, dk, dl); index 0 equals ``w0``.
    """
    batched = w0.ndim == 3
    if not batched:
        w0, A, D = w0[None], A[None], D[None]
    h = 1.0 / substeps
    out = np.empty((w0.shape[0], length) + w0.shape[1:])
    w = w0.astype(float).copy()
    out[:, 0] = w
    for t in range(1, length):
        for _ in range(substeps):
            k1 = rhs(w, A, D)
            k2 = rhs(w + 0.5 * h * k1, A, D)
            k3 = rhs(w + 0.5 * h * k2, A, D)
            k4 = rhs(w + h * k3, A, D)
            w = np.clip(w + (h / 6.0) * (k1 + 2 * k2 + 2 * k3 + k4), 0.0, W_MAX)
        out[:, t] = w
    return out if batched else out[0]


def flux(w: np.ndarray, D: np.ndarray) -> np.ndarray:
    """Instantaneous flow F[i, j, j'] = d_ijj' * max(0, w_ij' - w_ij) at state ``w`` (dk, dl)."""
    gap = w[:, None, :] - w[:, :, None]
    return D * np.maximum(gap, 0.0)

"""One D-Tracker regime Θ = {θ_d, θ_s, X_o} and its estimation (paper Algorithm 2).

    X^c ≈ X_d + X_s + X_o                                   (Eq. 1)
    X_d = W_core x_key W_key x_loc W_loc,  W_core = f_θ(θ, w0, L)   (Eq. 2-3)
    X_s = S_time x_key S_key x_loc S_loc                    (Eq. 4)

Differences from the paper (all documented in dtracker/README.md):
* f_θ is integrated with fixed-step RK4 instead of ``odeint``.
* The θ step is solved with scipy's bounded trust-region least squares (a
  Levenberg-Marquardt relative) on an exactly equivalent, much smaller residual:
  for fixed W, ||X - G x W|| = ||L_k^T (G - G*) L_l|| + const, where G* is the
  least-squares core and L the Cholesky factors of W W^T.
* S_time is constrained to be periodic: it is stored as one period
  ``Sphase`` (period, ds) and the ALS step runs on the phase-folded residual.
  Forecasting then repeats the pattern, as the reference code does.
* Initialisation uses a classical moving-average decomposition instead of STL.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy.optimize import least_squares

from . import mdl
from .ode import simulate_scaled
from .tensor_ops import (cp_als, decompose, mu_update_factors, ntd, reconstruct_cp,
                         reconstruct_trend, EPS)

A_BOUND = 0.3
D_BOUND = 1.0
W0_BOUND = 50.0
# Reference code (src/dtracker.py) integrates the ODE on t = linspace(0, 1, Lc): the whole
# window is ONE time unit, with a in [-2, 2] and d in [0, 1] (lmfit bounds).  Per observation
# step that is a in [-2, 2] / (Lc - 1), d in [0, 1] / (Lc - 1).  ``window_time=True`` uses these
# bounds; the legacy default (one time unit per step, a in [-0.3, 0.3]) lets a 39-step forecast
# grow by up to e^11.7 and blows up on a few windows.
A_BOUND_WINDOW = 2.0
D_BOUND_WINDOW = 1.0


def rate_bounds(length: int, time_scale: int = 1, window_time: bool = False) -> tuple[float, float]:
    """(a_max, d_max) per ODE time unit for a window of ``length`` observation steps."""
    if not window_time:
        return A_BOUND, D_BOUND
    units = max(length - 1, 1) / max(time_scale, 1)   # ODE units spanned by the window
    return A_BOUND_WINDOW / units, D_BOUND_WINDOW / units


@dataclass
class DTrackerModel:
    dk: int
    dl: int
    ds: int
    period: int
    t0: int                      # absolute time index of the window start (seasonal phase)
    lc: int                      # window length the model was fit on
    n_total: int                 # stream length used for outlier index bits
    Wkey: np.ndarray             # (dk, K) >= 0
    Wloc: np.ndarray             # (dl, L) >= 0
    A: np.ndarray                # (dk, dl) growth rates
    D: np.ndarray                # (dk, dl, dl) D[i, j, j'] flow j' -> j, >= 0
    w0: np.ndarray               # (dk, dl) >= 0
    Sphase: np.ndarray           # (period, ds)
    Skey: np.ndarray             # (ds, K)
    Sloc: np.ndarray             # (ds, L)
    Xo: np.ndarray               # (lc, K, L) sparse
    diffusion: bool = True
    time_scale: int = 1          # observation steps per ODE time unit
    history: list = field(default_factory=list)

    # ---------------------------------------------------------------- generate
    def latent(self, length: int) -> np.ndarray:
        return simulate_scaled(self.w0, self.A, self.D, length, self.time_scale)

    def trend(self, length: int) -> np.ndarray:
        return reconstruct_trend(self.latent(length), self.Wkey, self.Wloc)

    def seasonal(self, length: int) -> np.ndarray:
        K, L = self.Wkey.shape[1], self.Wloc.shape[1]
        if self.ds == 0:
            return np.zeros((length, K, L))
        phases = (self.t0 + np.arange(length)) % self.period
        return reconstruct_cp(self.Sphase[phases], self.Skey, self.Sloc)

    def outlier(self, length: int) -> np.ndarray:
        out = np.zeros((length,) + self.Xo.shape[1:])
        n = min(length, self.lc)
        out[:n] = self.Xo[:n]
        return out

    def predict(self, length: int) -> np.ndarray:
        """Fit for the first ``lc`` steps, forecast after that (outliers are not extrapolated)."""
        return self.trend(length) + self.seasonal(length) + self.outlier(length)

    def forecast(self, lf: int) -> np.ndarray:
        return self.predict(self.lc + lf)[self.lc:]

    # -------------------------------------------------------------------- MDL
    def model_cost(self) -> float:
        K, L = self.Wkey.shape[1], self.Wloc.shape[1]
        c = (mdl.array_cost(self.Wkey) + mdl.array_cost(self.Wloc) + mdl.array_cost(self.A)
             + mdl.array_cost(self.w0) + mdl.array_cost(self.Xo, (self.n_total, K, L)))
        if self.diffusion:
            c += mdl.array_cost(self.D)
        if self.ds:
            c += mdl.array_cost(self.Sphase) + mdl.array_cost(self.Skey) + mdl.array_cost(self.Sloc)
        return c

    def total_cost(self, X: np.ndarray) -> float:
        return self.model_cost() + mdl.data_cost(X, self.predict(X.shape[0]))

    # ------------------------------------------------------------- serialise
    def to_dict(self) -> dict:
        d = {k: getattr(self, k) for k in ("dk", "dl", "ds", "period", "t0", "lc", "n_total", "diffusion", "time_scale")}
        for k in ("Wkey", "Wloc", "A", "D", "w0", "Sphase", "Skey", "Sloc"):
            d[k] = np.asarray(getattr(self, k)).tolist()
        idx = np.nonzero(self.Xo)
        d["Xo_sparse"] = [list(map(int, i)) for i in idx] + [self.Xo[idx].tolist()]
        d["Xo_shape"] = list(self.Xo.shape)
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "DTrackerModel":
        kw = {k: d[k] for k in ("dk", "dl", "ds", "period", "t0", "lc", "n_total", "diffusion")}
        kw["time_scale"] = d.get("time_scale", 1)
        for k in ("Wkey", "Wloc", "A", "D", "w0", "Sphase", "Skey", "Sloc"):
            kw[k] = np.asarray(d[k], dtype=float)
        Xo = np.zeros(d["Xo_shape"])
        t, u, v, val = d["Xo_sparse"]
        Xo[t, u, v] = val
        kw["Xo"] = Xo
        if kw["ds"] == 0:
            K, L = kw["Wkey"].shape[1], kw["Wloc"].shape[1]
            kw["Sphase"] = np.zeros((kw["period"], 0))
            kw["Skey"], kw["Sloc"] = np.zeros((0, K)), np.zeros((0, L))
        return cls(**kw)


# ======================================================================= θ step
class _ThetaProblem:
    """Pack/unpack θ = {A, D, w0} and evaluate the reduced residual in batch."""

    def __init__(self, dk: int, dl: int, length: int, diffusion: bool, time_scale: int = 1,
                 window_time: bool = False):
        self.dk, self.dl, self.L, self.diffusion = dk, dl, length, diffusion
        self.time_scale = time_scale
        self.a_max, self.d_max = rate_bounds(length, time_scale, window_time)
        self.off = ~np.eye(dl, dtype=bool)
        self.n_a = dk * dl
        self.n_d = dk * dl * (dl - 1) if diffusion else 0

    def pack(self, A, D, w0):
        parts = [A.ravel(), w0.ravel()]
        if self.diffusion:
            parts.insert(1, D[:, self.off].ravel())
        return np.concatenate(parts)

    def unpack(self, x):
        """x (B, n) -> A (B, dk, dl), D (B, dk, dl, dl), w0 (B, dk, dl)."""
        B = x.shape[0]
        dk, dl = self.dk, self.dl
        A = x[:, : self.n_a].reshape(B, dk, dl)
        D = np.zeros((B, dk, dl, dl))
        if self.diffusion:
            D[:, :, self.off] = x[:, self.n_a: self.n_a + self.n_d].reshape(B, dk, dl * (dl - 1))
        w0 = x[:, self.n_a + self.n_d:].reshape(B, dk, dl)
        return A, D, w0

    def bounds(self):
        lo = [np.full(self.n_a, -self.a_max), np.zeros(self.n_d), np.zeros(self.n_a)]
        hi = [np.full(self.n_a, self.a_max), np.full(self.n_d, self.d_max), np.full(self.n_a, W0_BOUND)]
        return np.concatenate(lo), np.concatenate(hi)

    def simulate(self, x):
        A, D, w0 = self.unpack(np.atleast_2d(x))
        return simulate_scaled(w0, A, D, self.L, self.time_scale)  # (B, L, dk, dl)


def _cholesky(W: np.ndarray) -> np.ndarray:
    M = W @ W.T
    return np.linalg.cholesky(M + 1e-8 * (np.trace(M) / len(M) + 1.0) * np.eye(len(M)))


def fit_theta(target: np.ndarray, Wkey, Wloc, A, D, w0, diffusion=True, max_nfev=200, time_scale=1,
              window_time=False):
    """Update θ (and w0) so that f_θ(θ, w0, L) x W fits ``target`` (paper Eq. 5)."""
    L = target.shape[0]
    dk, dl = A.shape
    Mk_inv = np.linalg.inv(Wkey @ Wkey.T + 1e-8 * np.eye(dk))
    Ml_inv = np.linalg.inv(Wloc @ Wloc.T + 1e-8 * np.eye(dl))
    G_star = np.einsum("ia,tuv,au,bv,bj->tij", Mk_inv, target, Wkey, Wloc, Ml_inv, optimize=True)
    Lk, Ll = _cholesky(Wkey), _cholesky(Wloc)
    prob = _ThetaProblem(dk, dl, L, diffusion, time_scale, window_time)

    def residual_batch(xb):
        G = prob.simulate(xb)
        R = np.einsum("ia,btij,jc->btac", Lk, G - G_star, Ll, optimize=True)
        return R.reshape(xb.shape[0], -1)

    lo, hi = prob.bounds()
    x0 = np.clip(prob.pack(A, D, w0), lo, hi)

    def fun(x):
        return residual_batch(x[None])[0]

    def jac(x):
        h = 1e-6 * np.maximum(1.0, np.abs(x))
        h = np.where(x + h > hi, -h, h)
        xb = np.vstack([x[None], x[None] + np.diag(h)])
        R = residual_batch(xb)
        return ((R[1:] - R[0]) / h[:, None]).T

    res = least_squares(fun, x0, jac=jac, bounds=(lo, hi), method="trf", max_nfev=max_nfev,
                        x_scale="jac")
    A2, D2, w02 = prob.unpack(res.x[None])
    return A2[0], D2[0], w02[0]


def _init_theta(core: np.ndarray, diffusion: bool, a_max: float = A_BOUND, d_max: float = D_BOUND):
    w0 = np.maximum(core[0], 1e-3)
    end = np.maximum(core[-1], 1e-3)
    A = np.clip(np.log(end / w0) / max(core.shape[0] - 1, 1), -a_max, a_max)
    dk, dl = A.shape
    D = np.full((dk, dl, dl), min(0.01, 0.5 * d_max) if diffusion else 0.0)
    D[:, np.arange(dl), np.arange(dl)] = 0.0
    return A, D, w0


def _seasonal_step(R: np.ndarray, ds: int, period: int, t0: int, init=None, n_iter=10):
    """ALS on the phase-folded residual -> Sphase (period, ds), Skey, Sloc."""
    phases = (t0 + np.arange(R.shape[0])) % period
    folded = np.zeros((period,) + R.shape[1:])
    for p in range(period):
        sel = R[phases == p]
        if len(sel):
            folded[p] = sel.mean(axis=0)
    folded -= folded.mean(axis=0, keepdims=True)
    return cp_als(folded, ds, n_iter=n_iter, init=init)


# ================================================================ estimation
def estimate(X: np.ndarray, dk: int, dl: int, ds: int, period: int, t0: int = 0,
             n_total: int | None = None, n_iter: int = 4, diffusion: bool = True,
             outlier: bool = True, time_scale: int = 1, window_time: bool = False) -> DTrackerModel:
    """ModelEstimation (Algorithm 2) for one window X (Lc, K, L)."""
    Lc, K, L = X.shape
    n_total = n_total or Lc
    trend0, pattern0, _ = decompose(X, period, t0)

    core, Wkey, Wloc = ntd(trend0, dk, dl, n_iter=150)
    a_max, d_max = rate_bounds(Lc, time_scale, window_time)
    A, D, w0 = _init_theta(core[::time_scale], diffusion, a_max, d_max)
    A, D, w0 = fit_theta(trend0, Wkey, Wloc, A, D, w0, diffusion, time_scale=time_scale,
                         window_time=window_time)

    if ds:
        Sphase, Skey, Sloc = cp_als(pattern0, ds)
    else:
        Sphase, Skey, Sloc = np.zeros((period, 0)), np.zeros((0, K)), np.zeros((0, L))
    m = DTrackerModel(dk, dl, ds, period, t0, Lc, n_total, Wkey, Wloc, A, D, w0,
                      Sphase, Skey, Sloc, np.zeros_like(X), diffusion, time_scale)

    for _ in range(n_iter):
        Xs = m.seasonal(Lc)
        target = X - Xs - m.Xo
        m.A, m.D, m.w0 = fit_theta(target, m.Wkey, m.Wloc, m.A, m.D, m.w0, diffusion, max_nfev=60,
                                   time_scale=time_scale, window_time=window_time)
        core = m.latent(Lc)
        m.Wkey, m.Wloc = mu_update_factors(target, core, m.Wkey, m.Wloc, n_inner=5)
        # keep W_key rows at max 1; the system is homogeneous per keyword slice,
        # so the scale moves exactly into w0 (W_loc rows cannot be rescaled
        # independently because diffusion couples location groups).
        sk = m.Wkey.max(axis=1) + EPS
        m.Wkey /= sk[:, None]
        m.w0 = np.minimum(m.w0 * sk[:, None], W0_BOUND)
        Xd = m.trend(Lc)
        if ds:
            init = (m.Sphase, m.Skey, m.Sloc)
            m.Sphase, m.Skey, m.Sloc = _seasonal_step(X - Xd - m.Xo, ds, period, t0, init)
            Xs = m.seasonal(Lc)
        if outlier:
            m.Xo = mdl.sparsify(X - Xd - Xs, n_total)
        m.history.append(float(np.sqrt(np.mean((X - m.predict(Lc)) ** 2))))
    return m

"""D-Tracker single-regime model (re-implementation, CPU-friendly).

Model (paper: Higashiguchi et al., KDD 2025)
    X_hat(t) = X_trend(t) + X_seasonal(t) + X_outlier(t)                      (k x l slice)

  Trend    : X_trend(t) = W_key . V(t) . W_loc^T
             V(t) in R^{dk x dl} = latent interest of keyword-group i in location-group j
             governed by a reaction-diffusion system (one per keyword-group i):
                 dV_ij/dt = A_ij V_ij  +  sum_m D_i[j,m] * max(V_im - V_ij, 0)
                            `-reaction-'   `----------- diffusion -----------'
             -> interest grows/decays inside a group (A) and flows from a location group
                with higher interest m into a lower one j (D_i[j,m] >= 0).
  Seasonal : CP decomposition of rank ds, S_time repeated with period n_p for forecasting.
  Outlier  : sparse tensor chosen greedily while it lowers the MDL encoding cost.

Parameter estimation (alternating, as in the paper / official code):
  init   : non-negative Tucker (HALS) -> W_key, W_loc, latent core trajectories
           -> fit (A, D, V0) of every keyword-group to its trajectory by least squares
           -> CP on the residual for the seasonal factors
  loop   : (1) RD params (A, D, V0) jointly by bounded least squares on the trend residual
           (2) multiplicative (NMF-style) updates of W_key, W_loc
           (3) one CP-ALS sweep for seasonal factors
           (4) re-select sparse outliers
           until RMSE improvement < eps.

Differences to the official code (kept deliberately small, documented in README):
  * ODE integrated with a vectorised RK4 on the sampling grid instead of scipy.odeint,
    and the finite-difference Jacobian is evaluated for all parameters in ONE batched
    simulation -> ~50x faster, no lmfit dependency.
  * The official `residual_block` builds `pred` but returns the residual of the *old*
    parameters (self.gen_latent), so the joint RD update is effectively a no-op there.
    Here the residual uses the candidate parameters (what the paper describes).
  * A cap on ALS iterations (max_iter) so a laptop run has a bounded runtime.
"""
import numpy as np
import tensorly as tl
from scipy.optimize import least_squares
from tensorly.decomposition import non_negative_tucker_hals, parafac

from . import mdl

EPS = 1e-4


# ---------------------------------------------------------------- reaction diffusion
def rd_rhs(V, A, D):
    """V, A: (..., dk, dl)   D: (..., dk, dl, dl)  ->  dV/dt (..., dk, dl)."""
    gap = np.maximum(V[..., None, :] - V[..., :, None], 0.0)    # gap[..., i, j, m] = V_im - V_ij
    return A * V + np.einsum("...ijm,...ijm->...ij", D, gap)


def rd_simulate(V0, A, D, n_steps, h, substeps=2):
    """RK4 on the grid t_n = n*h, returns trajectory (..., n_steps, dk, dl)."""
    out = np.empty(V0.shape[:-2] + (n_steps,) + V0.shape[-2:])
    V = V0.copy()
    out[..., 0, :, :] = V
    s = h / substeps
    for n in range(1, n_steps):
        for _ in range(substeps):
            k1 = rd_rhs(V, A, D)
            k2 = rd_rhs(V + 0.5 * s * k1, A, D)
            k3 = rd_rhs(V + 0.5 * s * k2, A, D)
            k4 = rd_rhs(V + s * k3, A, D)
            V = V + s / 6.0 * (k1 + 2 * k2 + 2 * k3 + k4)
        V = np.clip(V, -1e3, 1e3)                     # numerical guard
        out[..., n, :, :] = V
    return out


class DTrackerModel:
    def __init__(self, Xc, dk, dl, ds, seasonal_period=52, diffusion=True, seasonal=True,
                 outlier=True, max_iter=12, tol=EPS, seed=0, a_max=2.0, rd_nfev=15, periodic_seasonal=False):
        self.Xc = np.asarray(Xc, dtype=float)
        self.lc, self.k, self.l = self.Xc.shape
        self.dk, self.dl, self.ds = int(dk), int(dl), int(ds if seasonal else 0)
        self.n_p = seasonal_period
        # periodic_seasonal=True: S(time) chỉ có n_p hàng (một chu kỳ), lặp lại trên cửa sổ và khi dự báo
        # (S(time) ∈ R^{n_p × d_s} như ký hiệu của paper). False: S(time) tự do dài lc (bản lite cũ).
        self.periodic = bool(periodic_seasonal) and self.lc >= seasonal_period
        self.diffusion, self.seasonal, self.outlier = diffusion, seasonal, outlier
        self.max_iter, self.tol = max_iter, tol
        self.a_max, self.rd_nfev = a_max, rd_nfev    # bound of growth rates |A| (official code: 2)
        self.h = 1.0 / (self.lc - 1)                  # time axis of the window is [0, 1]
        self.rng = np.random.default_rng(seed)
        self.Xo = np.zeros_like(self.Xc)
        self.n_iter = 0
        # off-diagonal mask of D (no self-diffusion)
        self.offdiag = ~np.eye(self.dl, dtype=bool)

    # ------------------------------------------------------------ packing helpers
    def _pack(self, A, D, V0):
        parts = [A.ravel(), V0.ravel()]
        if self.diffusion:
            parts.append(D[:, self.offdiag].ravel())
        return np.concatenate(parts)

    def _unpack(self, p):
        """p: (..., P) -> A, D, V0 with leading batch dims."""
        dk, dl = self.dk, self.dl
        b = p.shape[:-1]
        n = dk * dl
        A = p[..., :n].reshape(b + (dk, dl))
        V0 = p[..., n:2 * n].reshape(b + (dk, dl))
        D = np.zeros(b + (dk, dl, dl))
        if self.diffusion:
            D[..., self.offdiag] = p[..., 2 * n:].reshape(b + (dk, dl * (dl - 1)))
        return A, D, V0

    def _bounds(self, vmax):
        n = self.dk * self.dl
        lo = [np.full(n, -self.a_max), np.full(n, EPS)]
        hi = [np.full(n, self.a_max), np.full(n, vmax)]
        if self.diffusion:
            m = self.dk * self.dl * (self.dl - 1)
            lo.append(np.zeros(m))
            hi.append(np.ones(m))
        return np.concatenate(lo), np.concatenate(hi)

    # ------------------------------------------------------------ generators
    def gen_latent(self, length):
        return rd_simulate(self.V0, self.A, self.D, length, self.h)

    def gen_trend(self, length):
        return np.einsum("tij,ki,lj->tkl", self.gen_latent(length), self.Wkey, self.Wloc)

    def gen_seasonal(self, length):
        if self.ds == 0:
            return np.zeros((length, self.k, self.l))
        if self.periodic:
            St = self.Sp[np.arange(length) % self.n_p]
            return np.einsum("tr,kr,lr->tkl", St, self.Skey, self.Sloc)
        Xs = np.einsum("tr,kr,lr->tkl", self.Stime, self.Skey, self.Sloc)
        out = np.zeros((length, self.k, self.l))
        out[:min(length, self.lc)] = Xs[:min(length, self.lc)]
        for t in range(self.lc, length):              # repeat the last observed cycle
            out[t] = out[t - self.n_p]
        return out

    def gen_outlier(self, length):
        out = np.zeros((length, self.k, self.l))
        out[:min(length, self.lc)] = self.Xo[:min(length, self.lc)]
        return out                                    # outliers are not extrapolated

    def gen_forecast(self, length):
        return self.gen_trend(length) + self.gen_seasonal(length) + self.gen_outlier(length)

    # ------------------------------------------------------------ RD fitting
    def _fit_rd(self, residual_fn, p0, vmax, max_nfev):
        lo, hi = self._bounds(vmax)
        p0 = np.clip(p0, lo + 1e-9, hi - 1e-9)

        def jac(p):
            # batched forward finite differences: one simulation for all parameters
            P = p.size
            step = 1e-6 * np.maximum(1.0, np.abs(p))
            sign = np.where(p + step > hi, -1.0, 1.0)
            batch = np.repeat(p[None, :], P + 1, axis=0)
            batch[np.arange(1, P + 1), np.arange(P)] += sign * step
            R = residual_fn(batch)                    # (P+1, N)
            return ((R[1:] - R[0]) / (sign * step)[:, None]).T

        res = least_squares(lambda p: residual_fn(p[None, :])[0], p0, jac=jac,
                            bounds=(lo, hi), method="trf", max_nfev=max_nfev, x_scale="jac")
        return res.x

    def _init_rd(self, Vtraj):
        """Fit (A, D, V0) to the Tucker core trajectories V(t) (lc, dk, dl)."""
        vmax = max(0.15, 1.5 * float(Vtraj.max()))
        A0 = self.rng.uniform(EPS, 1e-3, (self.dk, self.dl))
        V00 = np.clip(Vtraj[0], EPS, vmax)
        D0 = np.zeros((self.dk, self.dl, self.dl))
        if self.diffusion:
            D0[:, self.offdiag] = 0.01

        def resid(batch):
            A, D, V0 = self._unpack(batch)
            traj = rd_simulate(V0, A, D, self.lc, self.h)
            return (traj - Vtraj).reshape(batch.shape[0], -1)

        p = self._fit_rd(resid, self._pack(A0, D0, V00), vmax, max_nfev=60)
        self.A, self.D, self.V0 = self._unpack(p)
        self.vmax = vmax

    def _update_rd(self, target):
        """Joint update of all RD parameters on the trend residual (paper Eq. ALS step)."""
        def resid(batch):
            A, D, V0 = self._unpack(batch)
            traj = rd_simulate(V0, A, D, self.lc, self.h)
            rec = np.einsum("btij,ki,lj->btkl", traj, self.Wkey, self.Wloc)
            return (rec - target[None]).reshape(batch.shape[0], -1)

        p = self._fit_rd(resid, self._pack(self.A, self.D, self.V0), self.vmax, max_nfev=self.rd_nfev)
        self.A, self.D, self.V0 = self._unpack(p)

    # ------------------------------------------------------------ factor updates
    def _update_W(self, target, mode):
        """Multiplicative update for W_key (mode=1) or W_loc (mode=2)."""
        V = self.gen_latent(self.lc)
        if mode == 1:
            S = np.einsum("tij,lj->til", V, self.Wloc)            # (t, dk, l)
            S1 = np.moveaxis(S, 1, 0).reshape(self.dk, -1)         # (dk, t*l)
            X1 = np.moveaxis(target, 1, 0).reshape(self.k, -1)
            W = self.Wkey
        else:
            S = np.einsum("tij,ki->tkj", V, self.Wkey)             # (t, k, dl)
            S1 = np.moveaxis(S, 2, 0).reshape(self.dl, -1)
            X1 = np.moveaxis(target, 2, 0).reshape(self.l, -1)
            W = self.Wloc
        num = np.clip(X1 @ S1.T, EPS, None)
        den = np.clip(W @ (S1 @ S1.T), EPS, None)
        W *= num / den

    def _update_seasonal(self, target):
        """One CP-ALS sweep warm-started from the current factors."""
        F = [self.Stime, self.Skey, self.Sloc]
        for mode in range(3):
            others = [F[m] for m in range(3) if m != mode]
            kr = tl.tenalg.khatri_rao(others)
            gram = (others[0].T @ others[0]) * (others[1].T @ others[1])
            F[mode] = tl.unfold(target, mode) @ kr @ np.linalg.pinv(gram)
        self.Stime, self.Skey, self.Sloc = F
        if self.periodic:
            self._fold()

    def _fold(self):
        """LS cho S(time) tuần hoàn = trung bình các hàng cùng pha (mọi pha có cùng ma trận thiết kế)."""
        ph = np.arange(self.lc) % self.n_p
        self.Sp = np.stack([self.Stime[ph == p].mean(0) for p in range(self.n_p)])
        self.Stime = self.Sp[ph]

    def _sparse_outliers(self, Xds):
        """Greedy outlier selection with the MDL criterion (official code's `sparse`)."""
        cost_unit = np.log(self.lc) + np.log(self.k) + np.log(self.l) + 32
        Xo = np.zeros_like(self.Xc)
        current = mdl.cost_E(self.Xc, Xds)
        resid = self.Xc - Xds
        order = np.argsort(resid.ravel())[::-1]       # largest positive residual first
        for idx in order[: resid.size // 10]:
            Xo.flat[idx] = resid.flat[idx]
            new = mdl.cost_E(self.Xc, Xds + Xo)
            if current - new < cost_unit:
                Xo.flat[idx] = 0.0
                break
            current = new
        return Xo

    # ------------------------------------------------------------ estimation
    def initialization(self):
        rank_t = min(self.lc, self.dk * self.dl - 1) if self.dk * self.dl > 1 else 1
        core, factors = non_negative_tucker_hals(
            tl.tensor(self.Xc), rank=[max(1, rank_t), self.dk, self.dl],
            n_iter_max=100, tol=1e-8, random_state=int(self.rng.integers(1 << 30)))
        Wtime, Wkey, Wloc = [np.asarray(f) for f in factors]
        # put the scale into the latent trajectories, keep W columns in [0, 1]
        sk, sl = Wkey.max(0) + 1e-12, Wloc.max(0) + 1e-12
        self.Wkey, self.Wloc = Wkey / sk, Wloc / sl
        Vtraj = np.einsum("tr,rij->tij", Wtime, np.asarray(core)) * sk[None, :, None] * sl[None, None, :]
        self._init_rd(Vtraj)
        self.Vtraj_init = Vtraj

        Xd_hat = self.gen_trend(self.lc)
        if self.ds > 0:
            cp = parafac(tl.tensor(self.Xc - Xd_hat), rank=self.ds, init="svd", n_iter_max=50,
                         random_state=0, normalize_factors=False)
            w, (St, Sk, Sl) = cp
            self.Stime, self.Skey, self.Sloc = np.asarray(St) * np.asarray(w)[None, :], np.asarray(Sk), np.asarray(Sl)
            if self.periodic:
                self._fold()

    def fit(self):
        self.initialization()
        prev = np.inf
        Xs_hat = self.gen_seasonal(self.lc)
        for it in range(1, self.max_iter + 1):
            target = self.Xc - Xs_hat - self.Xo
            self._update_rd(target)
            self._update_W(target, 1)
            self._update_W(target, 2)
            Xd_hat = self.gen_trend(self.lc)
            if self.ds > 0:
                self._update_seasonal(self.Xc - Xd_hat - self.Xo)
                Xs_hat = self.gen_seasonal(self.lc)
            if self.outlier:
                self.Xo = self._sparse_outliers(Xd_hat + Xs_hat)
            err = float(np.sqrt(np.mean((self.gen_forecast(self.lc) - self.Xc) ** 2)))
            self.n_iter = it
            if prev - err < self.tol:
                break
            prev = err
        self.rmse_fit = err
        return self

    # ------------------------------------------------------------ MDL
    def cost_M(self):
        return mdl.cost_M(self)

    def total_cost(self):
        return self.cost_M() + mdl.cost_E(self.Xc, self.gen_forecast(self.lc))

    def params(self):
        return {"A": self.A, "D": self.D, "V0": self.V0, "Wkey": self.Wkey, "Wloc": self.Wloc,
                "Stime": getattr(self, "Stime", None), "Skey": getattr(self, "Skey", None),
                "Sloc": getattr(self, "Sloc", None), "Xo": self.Xo}

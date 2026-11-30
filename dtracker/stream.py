"""Streaming D-Tracker (paper Algorithms 1, 3, 4).

At every ``dt`` steps the stream:
1. fits a fresh model Θ' on the current window X^c (ModelEstimation);
2. compares the MDL cost of keeping the current regime (extended from its start)
   against switching to Θ' (ModelUpdate). On a switch Θ' becomes the current
   regime and the ranks may move by one (RankUpdate);
3. forecasts ``lf`` steps ahead with Θ' (as the reference implementation does).

The state is plain Python data so it can be pickled and resumed when new
observations are appended (``extend``), which is how the demo updates live.
"""
from __future__ import annotations

import itertools
import time
from dataclasses import dataclass, field

import numpy as np

from . import mdl
from .model import DTrackerModel, estimate


@dataclass
class StreamConfig:
    lc: int
    lf: int
    period: int
    dt: int = 4
    rank_grid_dk: tuple = (1, 2, 3)
    rank_grid_dl: tuple = (2, 3, 4)
    rank_grid_ds: tuple = (0, 1, 2)
    max_dk: int = 4
    max_dl: int = 4
    max_ds: int = 4
    min_dk: int = 1
    min_dl: int = 1
    min_ds: int = 0
    n_iter: int = 4
    diffusion: bool = True
    rank_update: bool = True
    time_scale: int = 1         # observation steps per ODE time unit (dense data)
    window_time: bool = False   # rate bounds per window as the reference code (see model.rate_bounds)


@dataclass
class StepRecord:
    t: int                       # window is X[t - lc : t], forecast covers X[t : t + lf]
    regime: int                  # id of the current regime after this step
    switched: bool
    ranks: tuple
    cost_keep: float
    cost_switch: float
    runtime: float
    window_model: dict           # Θ' fit on this window (serialised)
    forecast: np.ndarray         # (lf, K, L), normalised scale


@dataclass
class Regime:
    id: int
    start: int                   # absolute index where the regime model's window starts
    end: int                     # last index it covered (exclusive), updated as it is kept
    model: dict


@dataclass
class StreamState:
    config: StreamConfig
    ranks: tuple = (2, 2, 1)
    steps: list = field(default_factory=list)
    regimes: list = field(default_factory=list)
    next_t: int = 0
    rank_log: list = field(default_factory=list)


class DTrackerStream:
    def __init__(self, config: StreamConfig, state: StreamState | None = None):
        self.cfg = config
        self.state = state or StreamState(config=config)

    # ------------------------------------------------------------ helpers
    def _fit(self, Xc, t0, ranks, n_total):
        dk, dl, ds = ranks
        return estimate(Xc, dk, dl, ds, self.cfg.period, t0=t0, n_total=n_total,
                        n_iter=self.cfg.n_iter, diffusion=self.cfg.diffusion,
                        time_scale=self.cfg.time_scale, window_time=self.cfg.window_time)

    def _valid(self, ranks, K, L):
        dk, dl, ds = ranks
        c = self.cfg
        return c.min_dk <= dk <= min(c.max_dk, K) and c.min_dl <= dl <= min(c.max_dl, L) \
            and c.min_ds <= ds <= min(c.max_ds, c.period - 1)

    # ------------------------------------------------------- Initialize
    def initialize(self, X: np.ndarray, progress=None):
        """Grid search the initial ranks on X[:lc] by MDL (Appendix A.1)."""
        cfg = self.cfg
        Xc = X[: cfg.lc]
        _, K, L = X.shape
        best = None
        grid = [r for r in itertools.product(cfg.rank_grid_dk, cfg.rank_grid_dl, cfg.rank_grid_ds)
                if self._valid(r, K, L)]
        for n, ranks in enumerate(grid):
            m = self._fit(Xc, 0, ranks, X.shape[0])
            c = m.total_cost(Xc)
            if progress:
                progress(f"init grid {n + 1}/{len(grid)} ranks={ranks} cost={c:.0f}")
            if best is None or c < best[0]:
                best = (c, ranks, m)
        _, ranks, m = best
        st = self.state
        st.ranks = ranks
        st.regimes = [Regime(0, 0, cfg.lc, m.to_dict())]
        st.rank_log.append((cfg.lc, ranks))
        st.next_t = cfg.lc
        return m

    # ------------------------------------------------------ RankUpdate
    def _rank_update(self, Xc, t0, current: DTrackerModel, n_total):
        st = self.state
        _, K, L = Xc.shape
        dk, dl, ds = st.ranks
        best_cost, best_ranks, best_model = current.total_cost(Xc), st.ranks, current
        for cand in [(dk - 1, dl, ds), (dk + 1, dl, ds), (dk, dl - 1, ds), (dk, dl + 1, ds),
                     (dk, dl, ds - 1), (dk, dl, ds + 1)]:
            if not self._valid(cand, K, L):
                continue
            m = self._fit(Xc, t0, cand, n_total)
            c = m.total_cost(Xc)
            if c < best_cost:
                best_cost, best_ranks, best_model = c, cand, m
        return best_ranks, best_model

    # ---------------------------------------------------------- one step
    def step(self, X: np.ndarray, t: int) -> StepRecord:
        cfg, st = self.cfg, self.state
        tic = time.time()
        n_total = X.shape[0]
        Xc = X[t - cfg.lc: t]
        cur = st.regimes[-1]
        cur_model = DTrackerModel.from_dict(cur.model)

        # keep: the current regime explains X[start:t] on its own
        seg = X[cur.start: t]
        keep_hat = cur_model.predict(t - cur.start)
        cost_keep = cur_model.model_cost() + mdl.data_cost(seg, keep_hat)

        # switch: current regime up to t - lc, new model for the window
        new_model = self._fit(Xc, t - cfg.lc, st.ranks, n_total)
        switch_hat = np.concatenate([keep_hat[: t - cfg.lc - cur.start], new_model.predict(cfg.lc)])
        cost_switch = cur_model.model_cost() + new_model.model_cost() + mdl.data_cost(seg, switch_hat)

        switched = cost_switch < cost_keep
        if switched:
            cur.end = t - cfg.lc
            regime_model = new_model
            if cfg.rank_update:
                ranks, regime_model = self._rank_update(Xc, t - cfg.lc, new_model, n_total)
                if ranks != st.ranks:
                    st.rank_log.append((t, ranks))
                st.ranks = ranks
            st.regimes.append(Regime(len(st.regimes), t - cfg.lc, t, regime_model.to_dict()))
        else:
            cur.end = t

        rec = StepRecord(t=t, regime=st.regimes[-1].id, switched=switched, ranks=tuple(st.ranks),
                         cost_keep=float(cost_keep), cost_switch=float(cost_switch),
                         runtime=time.time() - tic, window_model=new_model.to_dict(),
                         forecast=new_model.forecast(cfg.lf))
        st.steps.append(rec)
        return rec

    # ------------------------------------------------------------ run
    def next_step_time(self, n: int) -> int:
        """Steps are ``dt`` apart; the last one is pulled to ``n`` so the newest data always gets a forecast."""
        return min(self.state.next_t + self.cfg.dt, n)

    def extend(self, X: np.ndarray, progress=None):
        """Process every pending step for which a full window exists in X."""
        if not self.state.regimes:
            self.initialize(X, progress)
        while self.state.next_t < X.shape[0]:
            t = self.next_step_time(X.shape[0])
            rec = self.step(X, t)
            self.state.next_t = t
            if progress:
                progress(f"t={t}/{X.shape[0]} regime={rec.regime} ranks={rec.ranks} "
                         f"{'SWITCH ' if rec.switched else ''}{rec.runtime:.1f}s")
        return self.state

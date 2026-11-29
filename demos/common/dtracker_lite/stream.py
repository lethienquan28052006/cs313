"""Streaming D-Tracker: sliding window + MDL-based regime switching + rank update.

At every step t (every `dt` weeks):
  1. fit a fresh model on the latest window X[t-lc : t] with the current ranks
     and forecast the next lf weeks  (this is the forecast that is evaluated)
  2. compare two MDL costs on everything seen so far
        cost_keep   = costs of old regimes + current model extrapolated to t
        cost_switch = same, but the last lc weeks are explained by the new model
     if cost_switch < cost_keep  -> a new regime starts (interest dynamics changed)
  3. after a switch, try (dk +- 1, dl +- 1, ds +- 1) and keep the cheapest (RankUpdate)
Only the last lc weeks are ever re-fitted -> memory and time per step are constant.
"""
import time

import numpy as np
from joblib import Parallel, delayed

from . import mdl
from .model import DTrackerModel


def fit_model(Xc, dk, dl, ds, cfg, seed=0):
    m = DTrackerModel(Xc, dk, dl, ds, seasonal_period=cfg.get("period", 52),
                      diffusion=cfg.get("diffusion", True), seasonal=cfg.get("seasonal", True),
                      outlier=cfg.get("outlier", True), max_iter=cfg.get("max_iter", 12), seed=seed,
                      a_max=cfg.get("a_max", 2.0), rd_nfev=cfg.get("rd_nfev", 15),
                      periodic_seasonal=cfg.get("periodic_seasonal", False))
    return m.fit()


def _score(Xc, rank, cfg):
    t0 = time.time()
    m = fit_model(Xc, *rank, cfg)
    return {"dk": rank[0], "dl": rank[1], "ds": rank[2], "cost_M": m.cost_M(),
            "cost_E": mdl.cost_E(Xc, m.gen_forecast(len(Xc))), "cost_T": m.total_cost(),
            "rmse_fit": m.rmse_fit, "seconds": time.time() - t0}


def grid_search(Xc, cfg, dks=(2, 3, 4), dls=(2, 3, 4), dss=(0, 1, 2), n_jobs=4):
    """MDL model selection of (dk, dl, ds) on one window (official `--init 1`)."""
    ranks = [(a, b, c) for a in dks for b in dls for c in dss if cfg.get("seasonal", True) or c == 0]
    rows = Parallel(n_jobs=n_jobs)(delayed(_score)(Xc, r, cfg) for r in ranks)
    best = min(rows, key=lambda r: r["cost_T"])
    return (best["dk"], best["dl"], best["ds"]), rows


def rank_update(Xc, rank, current_cost, cfg, bounds, n_jobs=4):
    dk, dl, ds = rank
    (min_dk, max_dk), (min_dl, max_dl), (min_ds, max_ds) = bounds
    cands = []
    for d, lo, hi, idx in ((dk, min_dk, max_dk, 0), (dl, min_dl, max_dl, 1), (ds, min_ds, max_ds, 2)):
        for step in (+1, -1):
            if lo <= d + step <= hi:
                r = list(rank)
                r[idx] = d + step
                cands.append(tuple(r))
    if not cfg.get("seasonal", True):
        cands = [c for c in cands if c[2] == 0]
    if not cands:
        return rank
    rows = Parallel(n_jobs=n_jobs)(delayed(_score)(Xc, r, cfg) for r in cands)
    best = min(rows, key=lambda r: r["cost_T"])
    if best["cost_T"] < current_cost:
        return (best["dk"], best["dl"], best["ds"])
    return rank


class DTrackerStream:
    def __init__(self, lc=104, lf=13, dt=4, rank=(3, 2, 1), cfg=None, rankupdate=True,
                 bounds=((2, 4), (2, 4), (0, 2)), n_jobs=4, verbose=True, log=print):
        self.lc, self.lf, self.dt = lc, lf, dt
        self.rank = tuple(rank)
        self.cfg = cfg or {}
        self.rankupdate = rankupdate
        self.bounds = bounds
        self.n_jobs = n_jobs
        self.verbose = verbose
        self.log = log

    def run(self, X):
        lc, lf, dt = self.lc, self.lf, self.dt
        n = X.shape[0]
        X_hat = np.zeros_like(X)
        model_db = []                      # finished regimes (cost of their parameters)
        windows = []
        switches = []
        ts = 0

        t0 = time.time()
        model = fit_model(X[:lc], *self.rank, self.cfg)
        regimes = [{"start": 0, "rank": self.rank, "model": model}]
        if self.verbose:
            self.log(f"  init window [0,{lc}) rank={self.rank} ({time.time() - t0:.1f}s)")

        generated = None
        for t in range(lc + dt, n - lf + 1, dt):
            tic = time.time()
            Xc = X[t - lc:t]

            gen_keep = model.gen_forecast(t - ts)
            past = X_hat[:ts]
            cost_keep = mdl.cost_DB(model_db) + model.cost_M() + mdl.cost_E(X[:t], np.concatenate([past, gen_keep]))

            new = fit_model(Xc, *self.rank, self.cfg)
            full = new.gen_forecast(lc + lf)
            Xc_hat, Xf_hat = full[:lc], full[lc:]
            generated = np.concatenate([gen_keep[:-lc], Xc_hat])
            cost_switch = (mdl.cost_DB(model_db) + model.cost_M() + new.cost_M()
                           + mdl.cost_E(X[:t], np.concatenate([past, generated])))
            X_hat[ts:t - lc] = generated[:t - ts - lc]

            switched = cost_switch < cost_keep
            rank_used = self.rank
            if switched:
                model_db.append(model)
                ts = t - lc
                switches.append(ts)
                model = new
                if self.rankupdate:
                    cur = new.total_cost()
                    self.rank = rank_update(Xc, self.rank, cur, self.cfg, self.bounds, self.n_jobs)
                regimes.append({"start": ts, "rank": rank_used, "model": new})

            windows.append({
                "t": t, "Xf_hat": Xf_hat, "Xc_hat": Xc_hat, "rank": rank_used,
                "cost_keep": cost_keep, "cost_switch": cost_switch, "switch": switched,
                "seconds": time.time() - tic,
                "A": new.A.copy(), "D": new.D.copy(), "V0": new.V0.copy(), "h": new.h, "Wkey": new.Wkey.copy(), "Wloc": new.Wloc.copy(),
            })
            if self.verbose:
                flag = f"SWITCH -> regime from week {ts}, next rank={self.rank}" if switched else "keep"
                self.log(f"  t={t:3d} rank={rank_used} keep={cost_keep:,.0f} switch={cost_switch:,.0f} "
                         f"{flag} ({windows[-1]['seconds']:.1f}s)")

        if generated is not None:
            X_hat[t - lc:t] = generated[-lc:]
        return {"windows": windows, "switches": switches, "regimes": regimes, "X_hat": X_hat,
                "final_rank": self.rank, "final_model": model}

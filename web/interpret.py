"""Turn a D-Tracker step into what the UI shows: components, groups, diffusion and plain sentences.

Wording rule: sentences only say where the level rises, falls or spreads; they
never claim a cause.
"""
from __future__ import annotations

import datetime as dt

import numpy as np

from dtracker import DTrackerModel
from dtracker.ode import flux

from .datasets import DatasetSpec
from .network import network_layout


def _r(a, n=4):
    return np.round(np.asarray(a, dtype=float), n).tolist()


def future_dates(last: str, n: int, freq: str) -> list[str]:
    if freq == "5m":
        t0 = dt.datetime.fromisoformat(last)
        return [(t0 + dt.timedelta(minutes=5 * (i + 1))).strftime("%Y-%m-%dT%H:%M") for i in range(n)]
    if freq == "H":
        t0 = dt.datetime.fromisoformat(last)
        return [(t0 + dt.timedelta(hours=i + 1)).strftime("%Y-%m-%dT%H:00") for i in range(n)]
    step = dt.timedelta(days=7 if freq == "W" else 1)
    d0 = dt.date.fromisoformat(last[:10])
    return [(d0 + step * (i + 1)).isoformat() for i in range(n)]


def _scale(lo, hi, u, v):
    return float(hi[u, v] - lo[u, v]), float(lo[u, v])


def groups(W: np.ndarray) -> list[int]:
    """Group of each column = latent row with the largest (row-max normalised) loading."""
    Wn = W / (W.max(axis=1, keepdims=True) + 1e-12)
    return np.argmax(Wn, axis=0).tolist()


def group_labels(W: np.ndarray, names: list[str], max_names: int = 3) -> list[dict]:
    g = np.asarray(groups(W))
    Wn = W / (W.max(axis=1, keepdims=True) + 1e-12)
    out = []
    for j in range(W.shape[0]):
        members = [int(v) for v in np.nonzero(g == j)[0]]
        members.sort(key=lambda v: -Wn[j, v])
        top = members or [int(v) for v in np.argsort(-Wn[j])[:max_names]]
        shown = [names[v] for v in top[:max_names]]
        more = len(top) - len(shown)
        out.append({"id": j, "members": members, "label": ", ".join(shown) + (f" +{more}" if more > 0 else ""),
                    "empty": not members})
    return out


def noun(spec: DatasetSpec) -> str:
    return spec.noun


def analyse(spec: DatasetSpec, dates: list, raw: np.ndarray, X: np.ndarray, lo, hi,
            step, kw: int, loc: int, horizon: int) -> dict:
    lc, lf = spec.lc, spec.lf
    t = step.t
    m = DTrackerModel.from_dict(step.window_model)
    L = lc + lf
    trend, seas, outl = m.trend(L), m.seasonal(L), m.outlier(L)
    fit = trend + seas + outl
    win_dates = dates[t - lc: t]
    fut_avail = dates[t: t + lf]
    fut_dates = fut_avail + future_dates(fut_avail[-1] if fut_avail else win_dates[-1],
                                         lf - len(fut_avail), spec.freq)

    sc, off = _scale(lo, hi, kw, loc)
    actual = raw[t - lc: t + lf, kw, loc]
    precision = 12 if spec.map_view == "network" else 3
    series = {
        "dates": win_dates + fut_dates,
        "n_window": lc,
        "actual": _r(actual, precision),
        "trend": _r(trend[:, kw, loc] * sc + off, precision),
        "seasonal": _r(seas[:, kw, loc] * sc, precision),
        "outlier": _r(outl[:lc, kw, loc] * sc, precision),
        "fit": _r(fit[:lc, kw, loc] * sc + off, precision),
        "forecast": _r(fit[lc:, kw, loc] * sc + off, precision),
    }

    key_names = [k[1] for k in spec.keywords]
    loc_names = [l[1] for l in spec.locations]
    kgroups = group_labels(m.Wkey, key_names)
    lgroups = group_labels(m.Wloc, loc_names)
    lg_of = groups(m.Wloc)
    kg_of = groups(m.Wkey)

    latent = m.latent(L)
    w_now = latent[lc - 1]
    F = flux(w_now, m.D) if m.diffusion else np.zeros_like(m.D)

    # trend change per (keyword group, location group) in original units
    cells = []
    for i in range(m.dk):
        ks = [u for u, g in enumerate(kg_of) if g == i] or [int(np.argmax(m.Wkey[i]))]
        for j in range(m.dl):
            vs = [v for v, g in enumerate(lg_of) if g == j]
            if not vs:
                continue
            now = np.mean([trend[lc - 1, u, v] * (hi[u, v] - lo[u, v]) + lo[u, v] for u in ks for v in vs])
            then = np.mean([trend[L - 1, u, v] * (hi[u, v] - lo[u, v]) + lo[u, v] for u in ks for v in vs])
            pct = (then - now) / max(abs(now), 1e-9) * 100
            cells.append({"key_group": i, "loc_group": j, "growth": float(m.A[i, j]),
                          "trend_now": float(now), "trend_end": float(then), "pct": float(pct)})

    arrows = []
    for i in range(m.dk):
        for j in range(m.dl):
            for jp in range(m.dl):
                rel = F[i, j, jp] / max(w_now[i, j], 1e-6)
                if F[i, j, jp] > 1e-3 and rel > 0.005 and not lgroups[j]["empty"] and not lgroups[jp]["empty"]:
                    arrows.append({"key_group": i, "src": jp, "dst": j, "flux": float(F[i, j, jp]),
                                   "rel": float(rel)})
    arrows.sort(key=lambda a: -a["flux"])

    # anchor of each location group on the map: its most representative member
    # (highest W_loc loading); a geographic mean of a nation-wide group lands in
    # the middle of the country and hides the arrows
    cents = []
    for g in lgroups:
        if spec.map_view == "network":
            cents.append(None)
        elif g["members"]:
            v = g["members"][0]          # members are sorted by loading
            cents.append([float(spec.locations[v][2]), float(spec.locations[v][3])])
        else:
            cents.append(None)

    h = max(1, min(horizon, lf))
    fc_h = fit[lc + h - 1, kw] * (hi[kw] - lo[kw]) + lo[kw]   # every location on its own scale
    have_future = t + h - 1 < raw.shape[0]
    mapdata = [{"id": l[0], "name": l[1], "lat": l[2], "lon": l[3], "group": lg_of[v],
                "now": float(raw[t - 1, kw, v]), "forecast": float(fc_h[v]),
                "actual_h": float(raw[t + h - 1, kw, v]) if have_future else None}
               for v, l in enumerate(spec.locations)]

    out = {
        "t": t, "window": [win_dates[0], win_dates[-1]], "forecast_dates": fut_dates,
        "horizon": h, "horizon_date": fut_dates[h - 1], "future_known": len(fut_avail),
        "ranks": list(step.ranks), "regime": step.regime, "switched": step.switched,
        "cost_keep": step.cost_keep, "cost_switch": step.cost_switch,
        "series": series,
        "latent": {"dates": win_dates + fut_dates, "values": _r(latent.reshape(L, -1).T, 4),
                   "labels": [f"K{i + 1}·L{j + 1}" for i in range(m.dk) for j in range(m.dl)]},
        "Wkey": _r(m.Wkey / (m.Wkey.max(axis=1, keepdims=True) + 1e-12), 3),
        "Wloc": _r(m.Wloc / (m.Wloc.max(axis=1, keepdims=True) + 1e-12), 3),
        "A": _r(m.A, 4), "D": _r(m.D, 4),
        "key_groups": kgroups, "loc_groups": lgroups, "cells": cells,
        "arrows": arrows[:8], "centroids": cents, "map": mapdata,
        "n_outliers": int(np.count_nonzero(m.Xo)),
        "sentences": sentences(spec, kgroups, lgroups, cells, arrows, lf),
    }
    if spec.map_view == "network":
        out["network"] = network_layout(spec, lgroups)
    return out


def sentences(spec, kgroups, lgroups, cells, arrows, lf) -> list[str]:
    unit = {"5m": "mốc 5 phút", "H": "giờ", "D": "ngày"}.get(spec.freq, "tuần")
    group_word = "nhóm coin" if spec.map_view == "network" else "nhóm vùng"
    n = noun(spec)
    out = []
    for c in sorted(cells, key=lambda c: -abs(c["pct"])):
        if abs(c["pct"]) < 5:
            continue
        verb = "tăng" if c["pct"] > 0 else "giảm"
        out.append(f"Xu hướng nền của {kgroups[c['key_group']]['label']} dự kiến {verb} "
                   f"{abs(c['pct']):.0f}% trong {lf} {unit} tới ở {group_word} "
                   f"{c['loc_group'] + 1} ({lgroups[c['loc_group']]['label']}).")
        if len(out) >= 4:
            break
    for a in arrows[:3]:
        out.append(f"{n.capitalize()} {kgroups[a['key_group']]['label']} đang lan từ {group_word} {a['src'] + 1} "
                   f"({lgroups[a['src']]['label']}) sang {group_word} {a['dst'] + 1} ({lgroups[a['dst']]['label']}).")
    if not out:
        out.append(f"Không có thay đổi xu hướng nền đáng kể (dưới 5%) trong {lf} {unit} tới.")
    return out


def step_summary(spec, dates, X, steps) -> list[dict]:
    out = []
    for n, s in enumerate(steps):
        fut = X[s.t: s.t + spec.lf]
        k = fut.shape[0]
        mae = float(np.abs(s.forecast[:k] - fut).mean()) if k else None
        naive = float(np.abs(X[s.t - 1][None] - fut).mean()) if k else None
        out.append({"i": n, "t": s.t, "date": dates[s.t - 1], "regime": s.regime, "switched": s.switched,
                    "ranks": list(s.ranks), "mae": mae, "naive_mae": naive, "known": k,
                    "runtime": round(s.runtime, 2)})
    return out

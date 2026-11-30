"""FastAPI server for the D-Tracker demo.  Started by ./run.sh."""
from __future__ import annotations

import datetime as dt
import json
import os
import threading
import traceback
from contextlib import asynccontextmanager
from pathlib import Path

import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from dtracker.model import DTrackerModel
from data_sources import airquality, crypto

from . import store
from .datasets import DATASETS, load_tensor, normalize
from .evaluate import eval_path
from .interpret import analyse, future_dates, group_labels, groups, step_summary
from .scheduler import start_crypto_scheduler

STATIC = Path(__file__).parent / "static"


@asynccontextmanager
async def lifespan(_):
    stop_scheduler = start_crypto_scheduler(lambda: _refresh_job("crypto")) if os.getenv("CRYPTO_AUTO") == "1" else None
    try:
        yield
    finally:
        if stop_scheduler:
            stop_scheduler()


app = FastAPI(title="D-Tracker demo", lifespan=lifespan)


@app.middleware("http")
async def no_stale_pages(request, call_next):
    """Make the browser revalidate the page and its scripts on every load.

    Without this Chrome keeps an old index.html / app.js after the code changes
    (the server sends no cache headers), so new features silently do not show.
    Unchanged files still come back as a cheap 304 thanks to their ETag.
    """
    response = await call_next(request)
    path = request.url.path
    if path == "/" or path.endswith((".html", ".js", ".css")) and "/vendor/" not in path:
        response.headers["Cache-Control"] = "no-cache"
    return response
app.mount("/static", StaticFiles(directory=STATIC), name="static")

_cache: dict = {}
_cache_generation: dict = {ds: 0 for ds in DATASETS}
_jobs: dict = {ds: {"running": False, "log": [], "error": None, "finished_at": None,
                    "last_success_at": None, "snapshot": None} for ds in DATASETS}
_lock = threading.Lock()


def _get(ds: str) -> dict:
    if ds not in DATASETS:
        raise HTTPException(404, f"unknown dataset {ds}")
    while True:
        with _lock:
            if ds in _cache:
                return _cache[ds]
            generation = _cache_generation[ds]
        bundle = store.load(ds)
        if bundle is None:
            raise HTTPException(503, f"Chưa có kết quả D-Tracker cho '{ds}'. Chạy ./run.sh hoặc python -m web.store {ds}.")
        spec = DATASETS[ds]
        tensor = load_tensor(spec)
        n = len(bundle["dates"])
        raw = tensor.raw[:n] if tensor.dates[:n] == bundle["dates"] else tensor.raw
        X = normalize(raw, bundle["lo"], bundle["hi"])
        entry = {"spec": spec, "dates": bundle["dates"], "raw": raw, "X": X, "lo": bundle["lo"],
                 "hi": bundle["hi"], "stream": bundle["stream"]}
        with _lock:
            if generation != _cache_generation[ds]:
                continue  # a refresh finished during disk work: never reinsert the older load
            if ds in _cache:
                return _cache[ds]
            _cache[ds] = entry
            return entry


def _invalidate(ds: str) -> None:
    with _lock:
        _cache_generation[ds] += 1
        _cache.pop(ds, None)


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


@app.get("/api/datasets")
def datasets():
    out = []
    for ds, spec in DATASETS.items():
        out.append({"id": ds, "short": spec.short, "title": spec.title, "subtitle": spec.subtitle, "live": spec.live,
                    "ready": store.state_path(ds).exists()})
    return out


@app.get("/api/{ds}/meta")
def meta(ds: str):
    e = _get(ds)
    spec, st = e["spec"], e["stream"]
    dates = e["dates"]
    regimes = [{"id": r.id, "start": dates[r.start], "end": dates[min(r.end, len(dates)) - 1],
                "start_t": r.start, "end_t": r.end,
                "ranks": [r.model["dk"], r.model["dl"], r.model["ds"]]} for r in st.regimes]
    return {
        "id": ds, "short": spec.short, "title": spec.title, "subtitle": spec.subtitle, "source": spec.source,
        "unit": spec.unit, "freq": spec.freq, "lc": spec.lc, "lf": spec.lf, "period": spec.period,
        "dt": spec.dt, "live": spec.live, "map_view": spec.map_view, "start_at": spec.start_at,
        "horizons": list(spec.horizons), "default_h": spec.default_h,
        "keywords": [{"id": k[0], "label": k[1]} for k in spec.keywords],
        "locations": [{"id": l[0], "name": l[1], "lat": l[2], "lon": l[3], "region": l[4]}
                      for l in spec.locations],
        "first_date": dates[0], "last_date": dates[-1], "n_dates": len(dates),
        "regimes": regimes, "rank_log": [[dates[t - 1], list(r)] for t, r in st.rank_log],
        "steps": step_summary(spec, dates, e["X"], st.steps),
        "job": _jobs[ds],
    }


@app.get("/api/{ds}/step/{i}")
def step(ds: str, i: int, kw: int = 0, loc: int = 0, h: int = 7):
    e = _get(ds)
    steps = e["stream"].steps
    if not steps:
        raise HTTPException(404, "no steps yet")
    i = i if i >= 0 else len(steps) + i
    if not 0 <= i < len(steps):
        raise HTTPException(404, "step out of range")
    spec = e["spec"]
    if not (0 <= kw < len(spec.keywords) and 0 <= loc < len(spec.locations)):
        raise HTTPException(400, "bad kw/loc")
    out = analyse(spec, e["dates"], e["raw"], e["X"], e["lo"], e["hi"], steps[i], kw, loc, h)
    out["i"] = i
    return out


@app.get("/api/{ds}/regime/{regime_id}")
def regime_matrices(ds: str, regime_id: int):
    """Exact dynamics tensors of one saved active regime; never the step candidate model."""
    e = _get(ds)
    regimes = e["stream"].regimes
    selected = len(regimes) - 1 if regime_id == -1 else regime_id
    if not 0 <= selected < len(regimes):
        raise HTTPException(404, "regime out of range")
    regime = regimes[selected]
    model = DTrackerModel.from_dict(regime.model)
    spec = e["spec"]
    names = e["dates"]
    return {
        "id": selected,
        "start": names[regime.start],
        "end": names[min(regime.end, len(names)) - 1],
        "ranks": [model.dk, model.dl, model.ds],
        "model_kind": "active_regime",
        "A": model.A.tolist(),
        "D": model.D.tolist(),
        "key_groups": group_labels(model.Wkey, [item[1] for item in spec.keywords]),
        "loc_groups": group_labels(model.Wloc, [item[1] for item in spec.locations]),
    }


@app.get("/api/{ds}/series")
def series(ds: str, kw: int = 0, loc: int = 0, h: int = 7):
    """Whole observed series plus, for every step, the forecast made h steps ahead."""
    e = _get(ds)
    spec = e["spec"]
    sc, off = float(e["hi"][kw, loc] - e["lo"][kw, loc]), float(e["lo"][kw, loc])
    h = max(1, min(h, spec.lf))
    rolling = []
    for s in e["stream"].steps:
        idx = s.t + h - 1
        date = e["dates"][idx] if idx < len(e["dates"]) else \
            future_dates(e["dates"][-1], idx - len(e["dates"]) + 1, spec.freq)[-1]
        rolling.append({"date": date, "value": float(s.forecast[h - 1, kw, loc] * sc + off),
                        "made_at": e["dates"][s.t - 1], "regime": s.regime})
    values = e["raw"][:, kw, loc]
    return {"dates": e["dates"], "values": (values.tolist() if spec.map_view == "network" else np.round(values, 3).tolist()),
            "rolling": rolling}


@app.get("/api/{ds}/group_series")
def group_series(ds: str, i: int, loc: int = 0, lookback: int = 72):
    """Observed close prices rebased per coin, never any value after the chosen cutoff."""
    e = _get(ds)
    spec = e["spec"]
    if spec.map_view != "network" or not (0 <= loc < len(spec.locations)):
        raise HTTPException(400, "group_series requires a crypto coin")
    steps = e["stream"].steps
    i = i if i >= 0 else len(steps) + i
    if not 0 <= i < len(steps):
        raise HTTPException(404, "step out of range")
    step = steps[i]
    membership = groups(np.asarray(step.window_model["Wloc"]))
    learned_group = membership[loc]
    members = [v for v, group in enumerate(membership) if group == learned_group]
    n = max(1, min(lookback, spec.lc, step.t))
    raw = e["raw"][step.t - n:step.t, 0, :]
    series = []
    for v in members:
        values = raw[:, v]
        if values[0] <= 0:
            raise HTTPException(400, "cannot rebase a non-positive close price")
        series.append({"loc": v, "name": spec.locations[v][1],
                       "raw": values.tolist(), "rebased": (values / values[0] * 100).tolist()})
    return {"dates": e["dates"][step.t - n:step.t], "group": learned_group,
            "metric": "close_price", "rebased_to": 100, "series": series}


@app.get("/api/{ds}/groups_over_time")
def groups_over_time(ds: str):
    """Location group of every location at every step (for the 'how groups evolve' strip)."""
    e = _get(ds)
    out = []
    for s in e["stream"].steps:
        m = s.window_model
        out.append({"date": e["dates"][s.t - 1], "loc_groups": groups(np.asarray(m["Wloc"])),
                    "key_groups": groups(np.asarray(m["Wkey"]))})
    return out


def _claim_job(ds: str) -> bool:
    with _lock:
        job = _jobs[ds]
        if job["running"]:
            return False
        job.update(running=True, log=[], error=None)
        return True


def _refresh_job(ds: str):
    if not _claim_job(ds):
        return
    job = _jobs[ds]

    def log(msg):
        job["log"] = (job["log"] + [f"{dt.datetime.now():%H:%M:%S} {msg}"])[-200:]

    try:
        targets = [ds]
        if ds != "crypto" and DATASETS[ds].live:
            airquality.update(log=log)
            targets = [d for d, sp in DATASETS.items() if sp.live and d != "crypto"]
        for d in targets:
            if d == "crypto":
                bundle = store.build_locked(d, progress=log, fetch=lambda: crypto.update_unlocked(log=log))
            else:
                bundle = store.build(d, progress=log)
            _invalidate(d)
            if d == ds:
                job["last_success_at"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
                job["snapshot"] = bundle["dates"][-1] if bundle["dates"] else None
    except Exception as exc:  # surfaced in the UI
        job["error"] = f"{exc}"
        log(traceback.format_exc(limit=2))
    finally:
        job["running"] = False
        job["finished_at"] = dt.datetime.now().isoformat(timespec="seconds")


@app.post("/api/{ds}/refresh")
def refresh(ds: str):
    if ds not in DATASETS:
        raise HTTPException(404)
    job = _jobs[ds]
    if job["running"]:
        return job
    threading.Thread(target=_refresh_job, args=(ds,), daemon=True).start()
    return job


@app.get("/api/{ds}/status")
def status(ds: str):
    if ds not in DATASETS:
        raise HTTPException(404)
    return _jobs[ds]


@app.get("/api/{ds}/eval")
def evaluation(ds: str):
    """Baselines and ablations precomputed by ``python -m web.evaluate <ds>`` (empty when absent)."""
    if ds not in DATASETS:
        raise HTTPException(404)
    p = eval_path(ds)
    if not p.exists():
        return {"dataset": ds, "available": False, "methods": []}
    out = json.loads(p.read_text(encoding="utf-8"))
    out["available"] = True
    return out

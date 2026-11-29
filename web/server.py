"""FastAPI server for the D-Tracker demo.  Started by ./run.sh."""
from __future__ import annotations

import datetime as dt
import threading
import traceback
from pathlib import Path

import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from data_sources import airquality

from . import store
from .datasets import DATASETS, load_tensor, normalize
from .interpret import analyse, future_dates, groups, step_summary

STATIC = Path(__file__).parent / "static"
app = FastAPI(title="D-Tracker demo")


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
_jobs: dict = {ds: {"running": False, "log": [], "error": None, "finished_at": None} for ds in DATASETS}
_lock = threading.Lock()


def _get(ds: str) -> dict:
    if ds not in DATASETS:
        raise HTTPException(404, f"unknown dataset {ds}")
    with _lock:
        if ds in _cache:
            return _cache[ds]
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
        _cache[ds] = entry
    return entry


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
    return {"dates": e["dates"], "values": np.round(e["raw"][:, kw, loc], 3).tolist(), "rolling": rolling}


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


def _refresh_job(ds: str):
    job = _jobs[ds]

    def log(msg):
        job["log"] = (job["log"] + [f"{dt.datetime.now():%H:%M:%S} {msg}"])[-200:]

    try:
        targets = [ds]
        if DATASETS[ds].live:
            airquality.update(log=log)
            targets = [d for d, sp in DATASETS.items() if sp.live]   # one fetch feeds every live dataset
        for d in targets:
            store.build(d, progress=log)
            with _lock:
                _cache.pop(d, None)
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
    job.update(running=True, log=[], error=None)
    threading.Thread(target=_refresh_job, args=(ds,), daemon=True).start()
    return job


@app.get("/api/{ds}/status")
def status(ds: str):
    if ds not in DATASETS:
        raise HTTPException(404)
    return _jobs[ds]

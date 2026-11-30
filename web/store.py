"""Run the D-Tracker stream over a dataset and keep its state on disk.

The state is JSON (gzipped) so it survives library upgrades and can be shipped
with the repo for an instant first start.  When the dataset grows (live update)
the stream resumes from where it stopped, using the frozen normalisation.

    python -m web.store airquality        # build or resume
    python -m web.store ecommerce --rebuild
"""
from __future__ import annotations

import argparse
import gzip
import json
from dataclasses import asdict
from pathlib import Path

import numpy as np

from dtracker import DTrackerStream, Regime, StepRecord, StreamConfig, StreamState
from data_sources.locks import dataset_lock, temporary_output

from .datasets import DATASETS, ROOT, DatasetSpec, as_kl, load_tensor, norm_constants, normalize

STATE_DIR = ROOT / "data" / "processed" / "state"


def state_path(ds: str) -> Path:
    return STATE_DIR / f"{ds}.state.json.gz"


def _config(spec: DatasetSpec) -> StreamConfig:
    return StreamConfig(lc=spec.lc, lf=spec.lf, period=spec.period, dt=spec.dt,
                        rank_grid_dk=spec.rank_grid_dk, rank_grid_dl=spec.rank_grid_dl,
                        rank_grid_ds=spec.rank_grid_ds, min_dk=spec.min_ranks[0],
                        min_dl=spec.min_ranks[1], min_ds=spec.min_ranks[2], time_scale=spec.time_scale,
                        window_time=spec.window_time)


def _state_to_json(st: StreamState) -> dict:
    steps = []
    for s in st.steps:
        d = asdict(s)
        d["forecast"] = np.round(s.forecast, 5).tolist()
        steps.append(d)
    return {"config": asdict(st.config), "ranks": list(st.ranks), "next_t": st.next_t,
            "rank_log": [[t, list(r)] for t, r in st.rank_log],
            "regimes": [asdict(r) for r in st.regimes], "steps": steps}


def _state_from_json(d: dict) -> StreamState:
    cfg = StreamConfig(**{k: tuple(v) if isinstance(v, list) else v for k, v in d["config"].items()})
    steps = []
    for s in d["steps"]:
        s = dict(s)
        s["forecast"] = np.asarray(s["forecast"])
        s["ranks"] = tuple(s["ranks"])
        steps.append(StepRecord(**s))
    return StreamState(config=cfg, ranks=tuple(d["ranks"]), steps=steps,
                       regimes=[Regime(**r) for r in d["regimes"]], next_t=d["next_t"],
                       rank_log=[(t, tuple(r)) for t, r in d["rank_log"]])


def save(ds: str, bundle: dict) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    out = {"dataset": ds, "dates": bundle["dates"], "lo": bundle["lo"].tolist(),
           "hi": bundle["hi"].tolist(), "stream": _state_to_json(bundle["stream"])}
    with temporary_output(state_path(ds)) as tmp:
        with gzip.open(tmp, "wt", encoding="utf-8") as f:
            json.dump(out, f, separators=(",", ":"))
        tmp.replace(state_path(ds))


def load(ds: str) -> dict | None:
    p = state_path(ds)
    if not p.exists():
        return None
    with gzip.open(p, "rt", encoding="utf-8") as f:
        d = json.load(f)
    L = len(DATASETS[ds].locations)
    return {"dates": d["dates"], "lo": as_kl(d["lo"], L), "hi": as_kl(d["hi"], L),
            "stream": _state_from_json(d["stream"])}


def build(ds: str, rebuild: bool = False, progress=print) -> dict:
    """Build the stream state for ``ds`` or resume it on newly appended data."""
    spec = DATASETS[ds]
    tensor = load_tensor(spec)
    prev = None if rebuild else load(ds)
    if prev and (prev["dates"] != tensor.dates[: len(prev["dates"])]
                 or prev["stream"].config != _config(spec)):
        progress(f"[{ds}] saved state does not match the data/config; rebuilding")
        prev = None
    if prev:
        lo, hi, state = prev["lo"], prev["hi"], prev["stream"]
    else:
        lo, hi = norm_constants(spec, tensor.raw)
        state = None
    X = normalize(tensor.raw, lo, hi)
    stream = DTrackerStream(_config(spec), state)
    n_before = len(stream.state.steps)
    bundle = {"dates": tensor.dates, "lo": lo, "hi": hi, "stream": stream.state}

    def prog(msg):
        progress(f"[{ds}] {msg}")

    # save as we go so an interrupted first run is not lost
    def extend_and_save():
        if not stream.state.regimes:
            stream.initialize(X, prog)
        while stream.state.next_t < X.shape[0]:
            t = stream.next_step_time(X.shape[0])
            rec = stream.step(X, t)
            stream.state.next_t = t
            prog(f"t={t}/{X.shape[0]} ({tensor.dates[t - 1]}) regime={rec.regime} ranks={rec.ranks}"
                 f"{' SWITCH' if rec.switched else ''} {rec.runtime:.1f}s")
            if len(stream.state.steps) % 10 == 0:
                save(ds, bundle)

    extend_and_save()
    save(ds, bundle)
    prog(f"done: {len(stream.state.steps) - n_before} new step(s), {len(stream.state.steps)} total, "
         f"{len(stream.state.regimes)} regime(s)")
    return bundle


def build_locked(ds: str, rebuild: bool = False, progress=print, fetch=None) -> dict:
    """Serialize the complete optional-source-fetch plus build across host processes."""
    with dataset_lock(ds):
        if fetch:
            fetch()
        return build(ds, rebuild, progress)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("dataset", choices=sorted(DATASETS))
    ap.add_argument("--rebuild", action="store_true")
    a = ap.parse_args()
    build_locked(a.dataset, a.rebuild)

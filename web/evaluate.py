"""Forecast accuracy of D-Tracker against baselines and ablations on one dataset.

Uses the saved stream (``web.store``) for the full model, so its numbers are the
ones the demo shows, and reruns the stream with one component switched off for
each ablation:

* ``no_diffusion``  : D = 0, every latent group evolves on its own (paper Table 4 "w/o diffusion")
* ``no_seasonal``   : d_s fixed to 0, no seasonal CP component
* ``no_rank_update``: the ranks chosen at initialisation are kept for the whole stream

Baselines use the same window ``X[t - lc : t]`` as every D-Tracker step:

* ``naive``          : the last observed week, ``X[t - 1]``
* ``seasonal_naive`` : the same week one period earlier, ``X[t + h - 1 - period]``
* ``window_mean``    : the mean of the window

Errors follow the paper: the point forecast ``h`` steps after the window
(``X̂_{t + h - 1}`` against ``X_{t + h - 1}``) on the min-max normalised tensor,
averaged over every keyword, location and stream step that has the true value.

    python -m web.evaluate disease              # writes data/processed/eval/disease.eval.json + .metrics.csv
    python -m web.evaluate disease --jobs 3
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np

from . import store
from .datasets import DATASETS, ROOT, load_tensor, normalize

EVAL_DIR = ROOT / "data" / "processed" / "eval"

ABLATIONS = {
    "no_diffusion": ("D-Tracker không khuếch tán (D = 0)", {"diffusion": False}),
    "no_seasonal": ("D-Tracker không mùa vụ (d_s = 0)", {"rank_grid_ds": (0,), "min_ds": 0, "max_ds": 0}),
    "no_rank_update": ("D-Tracker không RankUpdate", {"rank_update": False}),
}
BASELINES = {
    "naive": "Giữ giá trị tuần cuối (naive)",
    "seasonal_naive": "Lặp lại cùng kỳ năm trước (seasonal naive)",
    "window_mean": "Trung bình cửa sổ",
}


def eval_path(ds: str) -> Path:
    return EVAL_DIR / f"{ds}.eval.json"


def _horizons(spec) -> list[int]:
    return [h for h in (spec.horizons or (spec.lf,)) if h <= spec.lf]


def _errors(pred_by_t: dict, X: np.ndarray, horizons) -> dict:
    """{h: (mae, rmse, n_steps)} over the steps whose target X[t + h - 1] exists."""
    out = {}
    for h in horizons:
        abs_err, sq_err, n = 0.0, 0.0, 0
        for t, pred in pred_by_t.items():
            if t + h - 1 >= X.shape[0]:
                continue
            e = pred(h) - X[t + h - 1]
            abs_err += np.abs(e).mean()
            sq_err += (e ** 2).mean()
            n += 1
        out[h] = (abs_err / n, float(np.sqrt(sq_err / n)), n) if n else (None, None, 0)
    return out


def _run_ablation(args):
    ds, key, X = args
    os.environ.setdefault("OMP_NUM_THREADS", "2")
    cfg = replace(store._config(DATASETS[ds]), **ABLATIONS[key][1])
    from dtracker import DTrackerStream
    tic = time.time()
    st = DTrackerStream(cfg).extend(X)
    return key, {s.t: s.forecast for s in st.steps}, time.time() - tic, len(st.regimes)


def evaluate(ds: str, jobs: int = 3, progress=print) -> dict:
    spec = DATASETS[ds]
    bundle = store.load(ds)
    if bundle is None:
        raise SystemExit(f"chưa có state cho {ds}: chạy `python -m web.store {ds}` trước")
    tensor = load_tensor(spec)
    n = len(bundle["dates"])
    X = normalize(tensor.raw[:n], bundle["lo"], bundle["hi"])
    horizons = _horizons(spec)
    steps = bundle["stream"].steps
    lc, period = spec.lc, spec.period

    methods = []

    def add(mid, label, kind, preds, extra=None):
        err = _errors(preds, X, horizons)
        row = {"id": mid, "label": label, "kind": kind,
               "mae": {str(h): err[h][0] for h in horizons},
               "rmse": {str(h): err[h][1] for h in horizons},
               "n": {str(h): err[h][2] for h in horizons}}
        row.update(extra or {})
        methods.append(row)
        progress(f"[{ds}] {mid:16s} " + "  ".join(
            f"h={h}: {err[h][0]:.4f}" for h in horizons if err[h][0] is not None))

    full = {s.t: s.forecast for s in steps}
    add("dtracker", "D-Tracker (đầy đủ)", "dtracker", {t: (lambda h, f=f: f[h - 1]) for t, f in full.items()},
        {"regimes": len(bundle["stream"].regimes)})

    ts = [s.t for s in steps]
    add("naive", BASELINES["naive"], "baseline", {t: (lambda h, t=t: X[t - 1]) for t in ts})
    add("seasonal_naive", BASELINES["seasonal_naive"], "baseline",
        {t: (lambda h, t=t: X[t + h - 1 - period]) for t in ts if t - period >= 0})
    add("window_mean", BASELINES["window_mean"], "baseline",
        {t: (lambda h, m=X[t - lc:t].mean(axis=0): m) for t in ts})

    tic = time.time()
    progress(f"[{ds}] chạy {len(ABLATIONS)} ablation song song ({jobs} tiến trình)…")
    with ProcessPoolExecutor(max_workers=jobs) as ex:
        for key, fc, secs, n_reg in ex.map(_run_ablation, [(ds, k, X) for k in ABLATIONS]):
            add(key, ABLATIONS[key][0], "ablation", {t: (lambda h, f=f: f[h - 1]) for t, f in fc.items()},
                {"regimes": n_reg, "runtime_s": round(secs, 1)})
    result = {
        "dataset": ds, "horizons": horizons, "n_steps": len(steps), "lc": lc, "period": period,
        "normalize": spec.normalize, "first_t": ts[0] if ts else None,
        "window": [bundle["dates"][0], bundle["dates"][-1]],
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "ablation_runtime_s": round(time.time() - tic, 1),
        "methods": methods,
    }
    EVAL_DIR.mkdir(parents=True, exist_ok=True)
    eval_path(ds).write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    with open(EVAL_DIR / f"{ds}.metrics.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["dataset", "method", "horizon", "metric", "value"])
        for m in methods:
            for h in horizons:
                for metric in ("mae", "rmse"):
                    v = m[metric][str(h)]
                    if v is not None:
                        w.writerow([ds, m["id"], h, metric.upper(), f"{v:.6f}"])
    progress(f"[{ds}] wrote {eval_path(ds)}")
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Baselines and ablations for one demo dataset")
    ap.add_argument("dataset", choices=sorted(DATASETS))
    ap.add_argument("--jobs", type=int, default=3)
    a = ap.parse_args()
    evaluate(a.dataset, a.jobs)

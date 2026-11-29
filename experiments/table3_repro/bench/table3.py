"""Build a Table-3-style table from our runs -> logs/table3.md.
python -m bench.table3"""
import json
import math
import os
import sys

import numpy as np

from bench import data, protocol

W = data.W
sys.path.insert(0, W)
from parse_results import PAPER, BASE_NAMES, BASE_MAE, parse_log  # noqa: E402

DS = ["device", "pythonlib", "vod", "chatapp", "programming", "covid"]
NAME = {"device": "Device", "pythonlib": "Pythonlib", "vod": "VoD", "chatapp": "Chatapp",
        "programming": "Language", "covid": "Covid-19"}
BL = ["dismo", "patchtst", "autoformer", "autoformer_small", "deepar", "last", "cost"]
BLN = {"dismo": "DISMO", "patchtst": "PatchTST", "autoformer": "Autoformer", "autoformer_small": "Autoformer (small)",
       "last": "LaST", "cost": "CoST", "deepar": "DeepAR"}
# where each column's outputs live (autoformer_small = first run with d_model 64, kept for comparison)
OUTDIR = {"autoformer_small": os.path.join("bench_out_v1", "autoformer_dmodel64")}
SKIP = {"cost", "patchtst"}   # excluded by the team (2026-11-29): paper values only
# patchtst ran, but only under a reduced tuning budget (5 trials, <=30 epochs), so it is left out of the comparison
SKIP_LABEL = {"PatchTST": "excluded"}


def running(m, ds):
    """True only if the job's process is alive right now."""
    import subprocess
    r = subprocess.run(["pgrep", "-f", f"bench.run --method {m} --dataset {ds}( |$)"], capture_output=True)
    return r.returncode == 0


def dtracker(ds, init1):
    if ds == "covid":
        name = "covid_sp52_init1" if init1 else "covid_sp52"
    else:
        name = f"{ds}_init1" if init1 else ds
    return parse_log(os.path.join(W, "logs", name + ".txt"))


def baseline(m, ds):
    """{lf: (mae, rmse, flag)}; flag '†' = forecasts clipped to [0,1] because raw diverged."""
    if m in SKIP:
        return None
    base = os.path.join(W, OUTDIR.get(m, os.path.join("bench_out", m)), ds)
    f = os.path.join(base, "score.json")
    if not os.path.exists(f):
        return None
    sc = {int(k): tuple(v) for k, v in json.load(open(f)).items()}
    bad = any(not math.isfinite(v[0]) or v[0] > 10 for v in sc.values())
    if not bad:
        return {k: (a, b, "") for k, (a, b) in sc.items()}
    p = np.load(os.path.join(base, "preds.npz"))
    preds = {int(t): np.clip(np.nan_to_num(p[t], nan=0.0, posinf=1.0, neginf=0.0), 0, 1) for t in p.files}
    cl = protocol.score(preds, data.load(ds), data.horizons(ds))
    return {k: (a, b, "†") for k, (a, b) in cl.items()}


def main():
    cols = ["D-Tracker (init=0)", "D-Tracker (init=1)"] + [BLN[m] for m in BL]
    out = ["# Table 3 reproduction (MAE / RMSE, ×10⁻², lower is better)", "",
           "Bold = best MAE in the row among our runs. `not run (paper MAE x)` = we did not run it; "
           "the paper's MAE is shown for reference and is not part of the bold ranking. "
           "`excluded (paper MAE x)` = PatchTST ran, but only under a reduced tuning budget "
           "(5 trials, ≤30 epochs, patience 5 vs 20 / 100 / 10 for the other tuned baselines), so the team left it out "
           "of the comparison; the paper's MAE is shown instead. "
           "† = raw forecasts diverged; scored after clipping to [0,1] (our post-processing).", "",
           "| Dataset | lf | " + " | ".join(cols) + " |",
           "|---|---|" + "---|" * len(cols)]
    for ds in DS:
        runs = [dtracker(ds, False), dtracker(ds, True)]
        runs = [{k: (a, b, "") for k, (a, b) in r.items()} for r in runs]
        runs += [baseline(m, ds) for m in BL]
        for lf in data.horizons(ds):
            vals = [r.get(lf) if r else None for r in runs]
            maes = [round(v[0], 2) for v in vals if v]
            best = min(maes) if maes else None
            cells = []
            for ci, v in enumerate(vals):
                if not v:
                    col = cols[ci]
                    key = {n: k for k, n in BLN.items()}.get(col)
                    if key and running(key, ds):
                        cells.append("running")
                    elif col in BASE_NAMES:      # not run by us (user decision): show paper MAE, marked
                        pm = BASE_MAE[ds][PAPER[ds][0].index(lf)][BASE_NAMES.index(col)]
                        cells.append(f"{SKIP_LABEL.get(col, 'not run')} (paper MAE {pm:.2f})")
                    else:
                        cells.append("–")
                    continue
                s = f"{v[0]:.2f} / {v[1]:.2f}{v[2]}"
                cells.append(f"**{s}**" if round(v[0], 2) == best else s)
            out.append(f"| {NAME[ds]} | {lf} | " + " | ".join(cells) + " |")

    out += ["", "## Paper Table 3 MAE (×10⁻², for reference)", "",
            "| Dataset | lf | D-Tracker | " + " | ".join(BASE_NAMES) + " |",
            "|---|---|---|" + "---|" * len(BASE_NAMES)]
    for ds in DS:
        hs, maes, _ = PAPER[ds]
        for i, lf in enumerate(hs):
            row = BASE_MAE[ds][i]
            out.append(f"| {NAME[ds]} | {lf} | {maes[i]:.2f} | " + " | ".join(f"{v:.2f}" for v in row) + " |")
    txt = "\n".join(out) + "\n"
    open(os.path.join(W, "logs", "table3.md"), "w").write(txt)
    print(txt)
    write_csv(os.path.join(W, "logs", "table3.csv"))


def write_csv(path):
    """cs313 docs/interfaces.md sec.4 format: dataset,method,horizon,metric,value (x1e-2).
    source = ours | paper; note = clip01 when DISMO forecasts were clipped."""
    rows = ["dataset,method,horizon,metric,value,source,note"]
    for ds in DS:
        runs = {"D-Tracker (init=0)": dtracker(ds, False), "D-Tracker (init=1)": dtracker(ds, True)}
        runs = {k: {h: (a, b, "") for h, (a, b) in r.items()} for k, r in runs.items()}
        runs.update({BLN[m]: baseline(m, ds) for m in BL})
        for meth, r in runs.items():
            for h, v in sorted((r or {}).items()):
                note = "clip01" if v[2] else ""
                rows += [f"{ds},{meth},{h},MAE,{v[0]:.6f},ours,{note}", f"{ds},{meth},{h},RMSE,{v[1]:.6f},ours,{note}"]
        hs, maes, rmses = PAPER[ds]
        for i, h in enumerate(hs):
            rows += [f"{ds},D-Tracker,{h},MAE,{maes[i]},paper,", f"{ds},D-Tracker,{h},RMSE,{rmses[i]},paper,"]
            rows += [f"{ds},{n},{h},MAE,{v},paper," for n, v in zip(BASE_NAMES, BASE_MAE[ds][i])]
    open(path, "w").write("\n".join(rows) + "\n")


if __name__ == "__main__":
    main()

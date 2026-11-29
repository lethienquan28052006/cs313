"""Chạy D-Tracker trên tensor chất lượng không khí Việt Nam và xuất kết quả cho giao diện web.

Quy trình (giống mục 4–5 của paper, thu nhỏ để chạy trên laptop):
  1. Đọc `data/processed/vn_air.csv.gz` -> tensor (T tuần, K chất, L tỉnh), thứ tự chữ cái như code gốc.
  2. MDL chọn (dk, dl, ds) trên cửa sổ đầu tiên (grid search, không cần người dùng chọn rank).
  3. Streaming: cứ `dt` tuần fit lại trên `lc` tuần gần nhất, dự báo `lf` tuần, MDL quyết định có chuyển regime
     hay không, RankUpdate thử ±1 cho một rank. Chạy song song bản đầy đủ và bản *bỏ diffusion* (ablation).
  4. Baseline trên đúng các cửa sổ đó: Naive, Seasonal naive (52 tuần), ETS Holt damped.
  5. Diễn giải: nhóm chất (W_key), nhóm tỉnh (W_loc), tốc độ A, ma trận khuếch tán D, phân rã
     trend / seasonal / outlier, outlier đối chiếu điểm cháy NASA FIRMS.
  6. Fit thêm một mô hình trên `lc` tuần mới nhất để dự báo *tiến* 13 tuần (chưa có dữ liệu thật).
  7. Ghi `web/data/results.json` (giao diện), `outputs/metrics.csv`, `outputs/summary.json`, hình PNG trong `figures/`.

Chạy:  python src/run_pipeline.py            (đầy đủ, khoảng 3–6 phút trên laptop 8+ nhân)
       python src/run_pipeline.py --quick    (tập dượt, khoảng 1 phút)
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

import numpy as np
import pandas as pd
import psutil
from joblib import Parallel, delayed

HERE = Path(__file__).resolve().parent
DEMO = HERE.parent
REPO = DEMO.parent.parent
sys.path.insert(0, str(DEMO.parent / "common"))

from dtracker_lite import baselines, mdl  # noqa: E402
from dtracker_lite.model import rd_simulate  # noqa: E402
from dtracker_lite.stream import DTrackerStream, fit_model, grid_search  # noqa: E402

DATA = REPO / "data" / "processed"
OUT = DEMO / "outputs"
WEB = DEMO / "web" / "data"
FIG = DEMO / "figures"

POLLUTANT_VI = {"CO": "CO (khí thải đốt cháy)", "NO2": "NO₂ (giao thông, công nghiệp)",
                "O3": "O₃ (ô-zôn quang hóa)", "PM10": "PM10 (bụi thô)", "PM2.5": "PM2.5 (bụi mịn)"}


def log(msg=""):
    print(msg, flush=True)


def auto_jobs(requested):
    if requested > 0:
        return requested
    free_gb = psutil.virtual_memory().available / 2 ** 30
    return int(max(1, min(psutil.cpu_count() or 2, (free_gb - 1) / 0.35, 16)))


# ------------------------------------------------------------------ data
def load_tensor(path):
    """CSV dạng long (interfaces.md) -> tensor (T, K, L); thứ tự chữ cái như code gốc."""
    df = pd.read_csv(path)
    keys, geos = sorted(df["query"].unique()), sorted(df["geo"].unique())
    piv = df.pivot_table(index="date", columns=["query", "geo"], values="volume").sort_index()
    X = np.zeros((len(piv), len(keys), len(geos)))
    for i, q in enumerate(keys):
        for j, g in enumerate(geos):
            X[:, i, j] = piv[(q, g)].fillna(0).to_numpy()
    return X, list(piv.index), keys, geos


def rnd(a, nd=3):
    return np.round(np.asarray(a, dtype=float), nd).tolist()


# ------------------------------------------------------------------ evaluation
def errors(pred, truth):
    d = pred - truth
    return float(np.abs(d).mean()), float(np.sqrt((d ** 2).mean()))


def run_baselines(X, ts, lc, lf, period, jobs):
    out = {"Naive": [], "Seasonal naive": [], "ETS (Holt damped)": []}
    for t in ts:
        out["Naive"].append(baselines.naive(X[t - lc:t], lf))
        out["Seasonal naive"].append(baselines.seasonal_naive(X[:t], lf, period))
    out["ETS (Holt damped)"] = Parallel(n_jobs=jobs)(delayed(baselines.ets_damped)(X[t - lc:t], lf) for t in ts)
    return {k: np.stack(v) for k, v in out.items()}


def model_cfg(cfg, **kw):
    return {"period": cfg["seasonal_period"], "max_iter": cfg["max_iter"],
            "periodic_seasonal": cfg.get("periodic_seasonal", True), **kw}


def run_stream(X, cfg, rank, diffusion, jobs):
    c = model_cfg(cfg, diffusion=diffusion)
    b = cfg["rank_bounds"]
    st = DTrackerStream(lc=cfg["lc"], lf=cfg["lf"], dt=cfg["dt"], rank=rank, cfg=c,
                        bounds=(tuple(b["dk"]), tuple(b["dl"]), tuple(b["ds"])), n_jobs=jobs,
                        verbose=diffusion, log=log)
    t0 = time.time()
    res = st.run(X)
    res["seconds"] = time.time() - t0
    return res


# ------------------------------------------------------------------ interpretation helpers
def order_groups(model, lat, keys):
    """Sắp nhóm tỉnh theo vĩ độ trọng tâm (Bắc -> Nam) và nhóm chất theo chất trội nhất, để màu/nhãn ổn định."""
    Wl = model.Wloc / (model.Wloc.sum(0, keepdims=True) + 1e-12)
    cen_lat = (Wl * lat[:, None]).sum(0)
    lo = np.argsort(-cen_lat)
    Wk = model.Wkey
    ko = np.argsort([-(Wk[:, i] * np.arange(len(keys))).sum() / (Wk[:, i].sum() + 1e-12) for i in range(Wk.shape[1])])
    return ko, lo


def describe(model, lat, lon, regions, keys, cfg, Vtraj=None):
    ko, lo = order_groups(model, lat, keys)
    Wk, Wl = model.Wkey[:, ko], model.Wloc[:, lo]
    A, D = model.A[ko][:, lo], model.D[ko][:, lo][:, :, lo]
    V = model.gen_latent(model.lc)[:, ko][:, :, lo]                # (t, dk, dl)
    # dòng khuếch tán thực tế: D_i[j,m] * trung bình max(V_im - V_ij, 0)   (từ m sang j)
    gap = np.maximum(V[:, :, None, :] - V[:, :, :, None], 0).mean(0)   # (dk, j, m)
    flux = D * gap
    share = Wl / (Wl.sum(0, keepdims=True) + 1e-12)
    groups_loc = []
    for g in range(Wl.shape[1]):
        top = np.argsort(-Wl[:, g])[:6]
        reg = pd.Series(np.asarray(regions)[np.argsort(-Wl[:, g])[:8]]).value_counts().index[0]
        groups_loc.append({"lat": float((share[:, g] * lat).sum()), "lon": float((share[:, g] * lon).sum()),
                           "region": reg, "top": top.tolist()})
    groups_key = []
    for g in range(Wk.shape[1]):
        top = [keys[i] for i in np.argsort(-Wk[:, g]) if Wk[i, g] > 0.25 * Wk[:, g].max()]
        groups_key.append({"top": top})
    return {"Wkey": rnd(Wk), "Wloc": rnd(Wl), "A": rnd(A), "D": rnd(D), "flux": rnd(flux, 4),
            "V": rnd(V), "groups_loc": groups_loc, "groups_key": groups_key,
            "rank": [int(model.dk), int(model.dl), int(model.ds)]}


def decomposition(model, start, lo_, span):
    """Các thành phần trên cửa sổ của mô hình, đưa về đơn vị µg/m³."""
    n = model.lc
    sc = span[None, :, None]
    trend = model.gen_trend(n) * sc + lo_[None, :, None]
    seas = model.gen_seasonal(n) * sc
    outl = model.Xo * sc
    return {"start": int(start), "trend": rnd(trend, 2), "seasonal": rnd(seas, 2), "outlier": rnd(outl, 2)}


# ------------------------------------------------------------------ figures for slides
def make_figures(res, keys, geos, names, dates, raw, lat, lon):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    FIG.mkdir(exist_ok=True)
    pal = ["#d1495b", "#edae49", "#00798c", "#30638e", "#6a4c93"]
    cur = res["latest"]["interp"]
    Wl = np.array(cur["Wloc"])
    g = Wl.argmax(1)
    top_lbl = {int(q) for gg in range(Wl.shape[1]) for q in np.argsort(-Wl[:, gg])[:6]}   # chỉ ghi tên vài tỉnh tiêu biểu
    fig, ax = plt.subplots(figsize=(4.2, 7))
    for j in range(len(geos)):
        ax.scatter(lon[j], lat[j], s=60 + 260 * Wl[j].max(), color=pal[g[j] % 5], alpha=.85, edgecolor="white")
        if j in top_lbl:
            ax.text(lon[j] + .15, lat[j], names[j], fontsize=6)
    flux = np.array(cur["flux"])                     # (dk, đích j, nguồn m)
    i, j_, m_ = np.unravel_index(flux.argmax(), flux.shape)
    for gg in range(Wl.shape[1]):
        ax.scatter([], [], color=pal[gg % 5], label=f"L{gg + 1}: " + ", ".join(names[q] for q in np.argsort(-Wl[:, gg])[:3]))
    ax.legend(loc="lower left", fontsize=6, frameon=False)
    if flux.max() > 0:
        ax.text(102.1, 9.0, f"Dòng mạnh nhất: L{m_ + 1} → L{j_ + 1}\n(nhóm chất K{i + 1}, {flux.max():.3f})", fontsize=7)
    ax.set_title("Nhóm tỉnh ẩn W_loc (cửa sổ mới nhất)", fontsize=9)
    ax.set_xlim(102, 110.2); ax.set_ylim(8.3, 23.6); ax.set_aspect("equal"); ax.axis("off")
    fig.tight_layout(); fig.savefig(FIG / "vn_air_diffusion_map.png", dpi=180); plt.close(fig)

    m = res["metrics"]
    fig, ax = plt.subplots(figsize=(6, 3))
    methods = list(m.keys())
    for i, h in enumerate(res["config"]["horizons"]):
        ax.bar(np.arange(len(methods)) + i * .25, [m[k][str(h)]["MAE"] for k in methods], .25, label=f"h = {h} tuần")
    ax.set_xticks(np.arange(len(methods)) + .25, methods, rotation=15, fontsize=7)
    ax.set_ylabel("MAE (dữ liệu chuẩn hóa)"); ax.legend(fontsize=7); ax.set_title("Sai số dự báo", fontsize=9)
    fig.tight_layout(); fig.savefig(FIG / "vn_air_metrics.png", dpi=180); plt.close(fig)

    k, j = keys.index("PM2.5"), geos.index("VN-HN")
    dec = res["latest"]["decomposition"]
    s = dec["start"]
    x = pd.to_datetime(dates[s:s + len(dec["trend"])])
    fig, ax = plt.subplots(figsize=(7, 3))
    ax.plot(x, raw[s:s + len(x), k, j], color="#999", lw=1, label="Thực tế")
    tr = np.array(dec["trend"])[:, k, j]
    se = np.array(dec["seasonal"])[:, k, j]
    ax.plot(x, tr, color=pal[3], lw=2, label="Trend (reaction-diffusion)")
    ax.plot(x, tr + se, color=pal[0], lw=1.4, label="Trend + seasonal")
    o = np.array(dec["outlier"])[:, k, j]
    ax.scatter(x[o > 0], (tr + se + o)[o > 0], color="k", s=14, zorder=5, label="Outlier (MDL)")
    ax.set_ylabel("PM2.5 (µg/m³)"); ax.legend(fontsize=7, ncol=2); ax.set_title("Phân rã PM2.5 – Hà Nội", fontsize=9)
    fig.tight_layout(); fig.savefig(FIG / "vn_air_decomposition_hanoi.png", dpi=180); plt.close(fig)


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true", help="cấu hình nhỏ để tập dượt (~1 phút)")
    ap.add_argument("--jobs", type=int, default=0, help="số tiến trình (0 = tự chọn theo CPU/RAM)")
    args = ap.parse_args()
    t_start = time.time()
    cfg = json.loads((DEMO / "config.json").read_text())
    if args.quick:
        cfg.update(cfg["quick"])
    jobs = auto_jobs(args.jobs)
    for d in (OUT, WEB):
        d.mkdir(parents=True, exist_ok=True)

    log(f"[1/7] Đọc dữ liệu ({'quick' if args.quick else 'full'} mode, {jobs} worker)")
    X100, dates, keys, geos = load_tensor(DATA / "vn_air.csv.gz")
    raw, *_ = load_tensor(DATA / "vn_air_raw.csv.gz")
    X = X100 / 100.0                                   # = min-max riêng từng chất về [0, 1]
    lo_, span = raw.min((0, 2)), raw.max((0, 2)) - raw.min((0, 2))
    T, K, L = X.shape
    prov = pd.read_csv(DEMO / "provinces.csv")
    pinfo = prov.groupby("geo").agg(province=("province", "first"), region=("region", "first"),
                                    new_province=("new_province", "first"),
                                    lat=("lat", "mean"), lon=("lon", "mean")).loc[geos]
    lat, lon = pinfo.lat.to_numpy(), pinfo.lon.to_numpy()
    names, regions = pinfo.province.tolist(), pinfo.region.tolist()
    lc, lf, dt = cfg["lc"], cfg["lf"], cfg["dt"]
    log(f"   tensor {T} tuần × {K} chất × {L} tỉnh  ({dates[0]} → {dates[-1]})")

    log("[2/7] MDL chọn (dk, dl, ds) trên cửa sổ đầu tiên")
    g = cfg["rank_grid"]
    t0 = time.time()
    rank, grid = grid_search(X[:lc], model_cfg(cfg),
                             dks=g["dk"], dls=g["dl"], dss=g["ds"], n_jobs=jobs)
    log(f"   chọn rank = {rank}  ({len(grid)} tổ hợp, {time.time() - t0:.0f}s)")

    log("[3/7] Streaming: bản đầy đủ + bản bỏ diffusion (chạy song song)")
    inner = max(1, jobs // 2)
    full, nodiff = Parallel(n_jobs=2, backend="loky")(
        delayed(run_stream)(X, cfg, rank, d, inner) for d in (True, False))
    ts = [w["t"] for w in full["windows"]]
    log(f"   {len(ts)} cửa sổ, {len(full['switches'])} lần chuyển regime, {full['seconds']:.0f}s")

    log("[4/7] Baseline trên cùng các cửa sổ")
    preds = {"D-Tracker": np.stack([w["Xf_hat"] for w in full["windows"]]),
             "D-Tracker (bỏ diffusion)": np.stack([w["Xf_hat"] for w in nodiff["windows"]])}
    preds.update(run_baselines(X, ts, lc, lf, cfg["seasonal_period"], jobs))
    truth = np.stack([X[t:t + lf] for t in ts])
    metrics, rows = {}, []
    for name, P in preds.items():
        metrics[name] = {}
        for h in cfg["horizons"]:
            mae, rmse = errors(P[:, h - 1], truth[:, h - 1])
            metrics[name][str(h)] = {"MAE": mae, "RMSE": rmse}
            rows += [("vn_air", name, h, "MAE", mae), ("vn_air", name, h, "RMSE", rmse)]
        mae, rmse = errors(P, truth)
        metrics[name]["all"] = {"MAE": mae, "RMSE": rmse}
        metrics[name]["per_pollutant"] = {k: errors(P[:, :, i], truth[:, :, i])[0] for i, k in enumerate(keys)}
    pd.DataFrame(rows, columns=["dataset", "method", "horizon", "metric", "value"]).to_csv(OUT / "metrics.csv", index=False)
    for name in metrics:
        log(f"   {name:28s} " + "  ".join(f"h{h}: MAE {metrics[name][str(h)]['MAE']:.4f}" for h in cfg["horizons"]))

    log("[5/7] Diễn giải các regime")
    regimes = []
    for r in full["regimes"]:
        m = r["model"]
        regimes.append({"start": int(r["start"]), "date": str(dates[r["start"]]), "rank": list(map(int, r["rank"])),
                        "interp": describe(m, lat, lon, regions, keys, cfg),
                        "decomposition": decomposition(m, r["start"], lo_, span)})
    windows = []
    for w in full["windows"]:
        class _M:  # nhẹ: chỉ cần A, D, W để mô tả từng cửa sổ trên thanh trượt
            pass
        mm = _M()
        mm.A, mm.D, mm.Wkey, mm.Wloc = w["A"], w["D"], w["Wkey"], w["Wloc"]
        ko, lo = order_groups(mm, lat, keys)
        Wl = w["Wloc"][:, lo]
        A_, D_ = w["A"][ko][:, lo], w["D"][ko][:, lo][:, :, lo]
        V_ = rd_simulate(w["V0"][ko][:, lo], A_, D_, lc, w["h"])
        flux = D_ * np.maximum(V_[:, :, None, :] - V_[:, :, :, None], 0).mean(0)
        windows.append({"t": int(w["t"]), "date": str(dates[w["t"] - 1]), "rank": list(map(int, w["rank"])),
                        "switch": bool(w["switch"]), "cost_keep": float(w["cost_keep"]),
                        "cost_switch": float(w["cost_switch"]), "seconds": round(w["seconds"], 2),
                        "A": rnd(A_), "D": rnd(D_), "flux": rnd(flux, 4), "V": rnd(V_),
                        "Wkey": rnd(w["Wkey"][:, ko]), "Wloc": rnd(Wl),
                        "forecast": rnd(w["Xf_hat"] * span[None, :, None] + lo_[None, :, None], 2)})

    log("[6/7] Mô hình trên cửa sổ mới nhất + dự báo tiến 13 tuần")
    cur_rank = tuple(full["final_rank"])
    latest = fit_model(X[-lc:], *cur_rank, model_cfg(cfg))
    fwd = latest.gen_forecast(lc + lf)[lc:]
    fwd_dates = [str((pd.Timestamp(dates[-1]) + pd.Timedelta(weeks=i + 1)).date()) for i in range(lf)]
    latest_d = {"start": T - lc, "date": str(dates[T - lc]), "rank": list(cur_rank),
                "interp": describe(latest, lat, lon, regions, keys, cfg),
                "decomposition": decomposition(latest, T - lc, lo_, span),
                "forward": {"dates": fwd_dates,
                            "dtracker": rnd(fwd * span[None, :, None] + lo_[None, :, None], 2),
                            "seasonal_naive": rnd(baselines.seasonal_naive(raw, lf, cfg["seasonal_period"]), 2)}}

    # outlier lớn nhất (trên cửa sổ mới nhất và các regime), đối chiếu điểm cháy FIRMS
    fires = pd.read_csv(DATA / "vn_air_fires.csv") if (DATA / "vn_air_fires.csv").exists() else pd.DataFrame(
        columns=["week", "geo", "fires"])
    fire_map = {(r.week, r.geo): int(r.fires) for r in fires.itertuples()}
    # MDL thường không chọn ô nào làm outlier trên dữ liệu trung bình tuần (cần phần dư ~7σ mới "đáng" 42 bit/ô),
    # nên bảng liệt kê các ô có phần dư X - trend - seasonal lớn nhất (theo z-score từng chất) và ghi rõ ô nào MDL chọn.
    fires_week = fires.groupby("week").fires.sum() if len(fires) else pd.Series(dtype=float)
    best = {}
    for src in [latest_d] + regimes[::-1]:
        d = src["decomposition"]
        s0, tr = d["start"], np.array(d["trend"])
        n = len(tr)
        res = raw[s0:s0 + n] - tr - np.array(d["seasonal"])
        z = res / (res.std(axis=(0, 2), keepdims=True) + 1e-9)
        o = np.array(d["outlier"])
        for idx in np.argsort(-z.ravel())[:80]:
            t, k, j = np.unravel_index(idx, z.shape)
            key = (s0 + t, k, j)
            if key not in best or z[t, k, j] > best[key]["z"]:
                wk = str(dates[s0 + t])
                best[key] = {"t": int(s0 + t), "date": wk, "pollutant": keys[k], "geo": geos[j], "province": names[j],
                             "z": round(float(z[t, k, j]), 2), "excess": round(float(res[t, k, j]), 2),
                             "value": round(float(raw[s0 + t, k, j]), 2), "mdl": bool(o[t, k, j] != 0),
                             "fires": fire_map.get((wk, geos[j])),
                             "fires_vn": int(fires_week[wk]) if wk in fires_week.index else None}
    outl = sorted(best.values(), key=lambda r: -r["z"])

    result = {
        "meta": {"title": "Không khí Việt Nam × D-Tracker", "created": time.strftime("%Y-%m-%d %H:%M"),
                 "mode": "quick" if args.quick else "full", "source": "Copernicus CAMS (Open-Meteo), NASA FIRMS",
                 "T": T, "K": K, "L": L, "runtime_s": None, "jobs": jobs},
        "config": {k: cfg[k] for k in ("lc", "lf", "dt", "horizons", "seasonal_period", "rank_grid")},
        "dates": [str(d) for d in dates], "pollutants": keys,
        "pollutant_label": {k: POLLUTANT_VI.get(k, k) for k in keys},
        "unit_lo": rnd(lo_, 3), "unit_span": rnd(span, 3),
        "provinces": [{"geo": g_, "name": n, "new": nw, "region": r, "lat": round(a, 4), "lon": round(b, 4)}
                      for g_, n, nw, r, a, b in zip(geos, names, pinfo.new_province, regions, lat, lon)],
        "raw": rnd(raw, 2),
        "fires_week": {str(k): int(v) for k, v in fires_week.items()},
        "mdl_grid": [{k: (float(v) if isinstance(v, (float, np.floating)) else v) for k, v in r.items()} for r in grid],
        "selected_rank": list(map(int, rank)),
        "switches": [int(s) for s in full["switches"]],
        "regimes": regimes, "windows": windows, "latest": latest_d,
        "baselines_h": {name: {str(h): rnd(P[:, h - 1] * span[None, :, None] + lo_[None, :, None], 2)
                               for h in cfg["horizons"]}
                        for name, P in preds.items() if name != "D-Tracker"},
        "metrics": metrics, "outliers": outl[:40],
        "timing": {"stream_full_s": full["seconds"], "stream_nodiff_s": nodiff["seconds"],
                   "per_window_s": [w["seconds"] for w in windows]},
    }
    log("[7/7] Ghi kết quả và hình")
    make_figures(result, keys, geos, names, dates, raw, lat, lon)
    result["meta"]["runtime_s"] = round(time.time() - t_start, 1)
    (WEB / "results.json").write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    summary = {"mode": result["meta"]["mode"], "runtime_s": result["meta"]["runtime_s"], "selected_rank": rank,
               "final_rank": list(cur_rank), "switch_dates": [str(dates[s]) for s in full["switches"]],
               "metrics": {k: {h: v[h] for h in v if h != "per_pollutant"} for k, v in metrics.items()},
               "top_outliers": outl[:10]}
    (OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    size = (WEB / "results.json").stat().st_size / 2 ** 20
    log(f"Xong sau {result['meta']['runtime_s']:.0f}s -> web/data/results.json ({size:.1f} MB), outputs/, figures/")


if __name__ == "__main__":
    main()

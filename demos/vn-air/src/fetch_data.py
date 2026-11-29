"""Tải dữ liệu chất lượng không khí cho 63 tỉnh/thành Việt Nam và dựng file CSV đúng `docs/interfaces.md`.

Nguồn chính thức
----------------
* Copernicus Atmosphere Monitoring Service (CAMS, chương trình Copernicus của EU), dữ liệu phân tích toàn cầu
  ~40 km, lấy qua Open-Meteo Air Quality API (miễn phí, không cần key):
  https://open-meteo.com/en/docs/air-quality-api
* NASA FIRMS (điểm cháy MODIS theo năm, file công khai cho Việt Nam) – chỉ dùng để *giải thích* outlier.

Cách dựng tensor
----------------
1. Lấy chuỗi theo giờ tại tỉnh lỵ của 63 tỉnh/thành (file `provinces.csv`, có cột tỉnh mới sau sáp nhập 2025).
2. Trung bình theo tuần (tuần bắt đầu từ thứ Hai, chỉ giữ tuần đủ 7 ngày).
3. Mỗi địa điểm = một tỉnh theo mã ISO 3166-2 cũ (63 mã, giống mã Google Trends đang dùng). Giữ 63 thay vì gộp 34
   vì l ≈ 50 địa điểm giống paper và MDL mới giữ được thành phần mùa vụ (xem README demo, mục 4).
   Nếu `provinces.csv` có nhiều điểm cùng `geo` thì lấy trung bình các điểm.
4. Xuất 2 file trong `data/processed/`:
     vn_air_raw.csv.gz : date, volume (µg/m³), query (chất), geo (mã tỉnh)  -> dùng để hiển thị
     vn_air.csv.gz     : như trên nhưng volume đã đưa về 0–100 *theo từng chất* (min-max trên toàn bộ tỉnh
                         và thời gian của chất đó) -> đúng hợp đồng `docs/interfaces.md`, chạy được bằng code gốc.
   kèm `vn_air.meta.md` và `vn_air_fires.csv` (số điểm cháy/tuần/tỉnh).

Chạy:  python src/fetch_data.py            (khoảng 1–2 phút)
"""
import argparse
import datetime as dt
import io
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import requests

HERE = Path(__file__).resolve().parent
DEMO = HERE.parent
REPO = DEMO.parent.parent
RAW = REPO / "data" / "raw" / "vn_air"
OUT = REPO / "data" / "processed"
API = "https://air-quality-api.open-meteo.com/v1/air-quality"
FIRMS = "https://firms.modaps.eosdis.nasa.gov/data/country/modis/{y}/modis_{y}_Vietnam.csv"


def last_full_week_end(today=None):
    """Chủ nhật gần nhất đã trọn tuần (CAMS ngày gần đây có thể là dự báo -> chừa 2 ngày)."""
    today = today or dt.date.today()
    d = today - dt.timedelta(days=2)
    return d - dt.timedelta(days=(d.weekday() + 1) % 7)


def fetch_cams(points, variables, start, end, cache, chunk=4, retries=8):
    """Tải theo lô vài điểm, cache từng điểm (Open-Meteo bản miễn phí giới hạn ~600 lượt/phút,
    tính theo số điểm × độ dài thời gian, nên gặp HTTP 429 thì chờ 1 phút rồi thử lại)."""
    frames, todo = [], []
    for p in points.itertuples():
        f = cache / f"cams_{p.lat:.4f}_{p.lon:.4f}_{start}_{end}.csv.gz"
        if f.exists():
            frames.append(pd.read_csv(f, parse_dates=["time"]).assign(point=p.point))
        else:
            todo.append((p, f))
    if frames:
        print(f"   dùng cache cho {len(frames)} điểm")
    for i in range(0, len(todo), chunk):
        part = todo[i:i + chunk]
        params = {
            "latitude": ",".join(f"{p.lat:.4f}" for p, _ in part),
            "longitude": ",".join(f"{p.lon:.4f}" for p, _ in part),
            "hourly": ",".join(variables),
            "start_date": start.isoformat(), "end_date": end.isoformat(),
            "timezone": "Asia/Bangkok", "domains": "cams_global",
        }
        for a in range(retries):
            try:
                r = requests.get(API, params=params, timeout=180)
                if r.status_code == 429:
                    raise RuntimeError("HTTP 429 (vượt giới hạn tần suất)")
                r.raise_for_status()
                js = r.json()
                break
            except Exception as e:
                if a == retries - 1:
                    raise
                wait = 65 if "429" in str(e) else 10 * (a + 1)
                print(f"   {e} -> chờ {wait}s rồi thử lại")
                time.sleep(wait)
        js = js if isinstance(js, list) else [js]
        for (p, f), loc in zip(part, js):
            h = pd.DataFrame(loc["hourly"])
            h["time"] = pd.to_datetime(h["time"])
            h.to_csv(f, index=False)
            frames.append(h.assign(point=p.point))
        print(f"   CAMS: {len(frames)}/{len(points)} điểm")
    return pd.concat(frames, ignore_index=True)


def weekly(hourly, start, end):
    h = hourly[(hourly.time >= pd.Timestamp(start)) & (hourly.time < pd.Timestamp(end) + pd.Timedelta(days=1))]
    h = h.assign(week=h.time.dt.normalize() - pd.to_timedelta(h.time.dt.weekday, unit="D"))
    return h.drop(columns="time").groupby(["point", "week"]).mean().reset_index()


def fetch_fires(points, years, cache):
    """Đếm điểm cháy MODIS (confidence >= 50) theo tuần, gán vào tỉnh lỵ gần nhất (<= 80 km)."""
    rows = []
    for y in years:
        f = cache / f"modis_{y}_Vietnam.csv"
        if not f.exists():
            r = requests.get(FIRMS.format(y=y), timeout=120)
            if r.status_code != 200:
                print(f"   FIRMS {y}: chưa có file năm (HTTP {r.status_code}) -> bỏ qua")
                continue
            f.write_bytes(r.content)
        df = pd.read_csv(f, usecols=["latitude", "longitude", "acq_date", "confidence"])
        rows.append(df[df.confidence >= 50])
        print(f"   FIRMS {y}: {len(rows[-1]):,} điểm cháy")
    if not rows:
        return pd.DataFrame(columns=["week", "geo", "fires"])
    df = pd.concat(rows, ignore_index=True)
    P = np.radians(points[["lat", "lon"]].to_numpy())
    Q = np.radians(df[["latitude", "longitude"]].to_numpy())
    # khoảng cách xấp xỉ (equirectangular) tới từng tỉnh lỵ
    dx = (Q[:, None, 1] - P[None, :, 1]) * np.cos((Q[:, None, 0] + P[None, :, 0]) / 2)
    dy = Q[:, None, 0] - P[None, :, 0]
    dist = 6371 * np.sqrt(dx ** 2 + dy ** 2)
    nn = dist.argmin(1)
    keep = dist[np.arange(len(df)), nn] <= 80
    d = pd.to_datetime(df.acq_date[keep])
    out = pd.DataFrame({"week": d - pd.to_timedelta(d.dt.weekday, unit="D"),
                        "geo": points.geo.to_numpy()[nn[keep]]})
    return out.groupby(["week", "geo"]).size().rename("fires").reset_index()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--end", help="ngày cuối (YYYY-MM-DD, chủ nhật); mặc định = tuần trọn gần nhất")
    ap.add_argument("--refresh", action="store_true", help="bỏ qua cache data/raw và tải lại")
    args = ap.parse_args()

    cfg = json.loads((DEMO / "config.json").read_text())
    pts = pd.read_csv(DEMO / "provinces.csv")
    RAW.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    start = dt.date.fromisoformat(cfg["start_date"])
    end = dt.date.fromisoformat(args.end) if args.end else last_full_week_end()
    names = cfg["pollutants"]                       # tên hiển thị -> tên biến Open-Meteo

    print(f"[1/4] Tải CAMS theo giờ: {len(pts)} điểm × {len(names)} chất, {start} → {end}")
    if args.refresh:
        for f in RAW.glob("cams_*.csv.gz"):
            f.unlink()
    hourly = fetch_cams(pts, list(names.values()), start, end, RAW)

    print("[2/4] Gộp theo tuần và theo tỉnh")
    w = weekly(hourly, start, end).merge(pts[["point", "geo"]], on="point")
    prov = w.drop(columns="point").groupby(["geo", "week"]).mean().reset_index()
    nan = prov[list(names.values())].isna().sum().sum()
    long = prov.melt(id_vars=["geo", "week"], var_name="var", value_name="volume")
    long["query"] = long["var"].map({v: k for k, v in names.items()})
    long = (long.rename(columns={"week": "date"})[["date", "volume", "query", "geo"]]
                .sort_values(["query", "geo", "date"]).fillna(0.0))
    long["date"] = long.date.dt.strftime("%Y-%m-%d")
    long["volume"] = long.volume.round(3)
    long.to_csv(OUT / "vn_air_raw.csv.gz", index=False)

    scaled = long.copy()
    stats = {}
    for q, g in scaled.groupby("query"):
        lo, hi = g.volume.min(), g.volume.max()
        stats[q] = (float(lo), float(hi))
        scaled.loc[g.index, "volume"] = (100 * (g.volume - lo) / (hi - lo)).round(4)
    scaled.to_csv(OUT / "vn_air.csv.gz", index=False)
    T = scaled.date.nunique()
    print(f"   tensor: {T} tuần × {scaled['query'].nunique()} chất × {scaled.geo.nunique()} tỉnh, ô trống = {nan}")

    print("[3/4] Tải điểm cháy NASA FIRMS (để giải thích outlier)")
    try:
        fires = fetch_fires(pts, range(start.year, end.year + 1), RAW)
        fires["week"] = pd.to_datetime(fires.week).dt.strftime("%Y-%m-%d")
        fires.to_csv(OUT / "vn_air_fires.csv", index=False)
    except Exception as e:
        print("   không tải được FIRMS:", e)

    print("[4/4] Ghi file mô tả")
    prov_tbl = pts.groupby(["geo", "province", "new_province", "region"]).point.apply(", ".join).reset_index()
    lines = [
        "# Dataset `vn_air` – chất lượng không khí theo tuần, 63 tỉnh/thành Việt Nam", "",
        f"- **Ngày tải:** {dt.date.today()}",
        f"- **Khoảng thời gian:** {long.date.min()} → {long.date.max()} ({T} tuần, tuần bắt đầu thứ Hai)",
        "- **Nguồn:** Copernicus Atmosphere Monitoring Service (CAMS global, ~40 km) qua Open-Meteo Air Quality API; "
        "điểm cháy: NASA FIRMS MODIS (file năm theo quốc gia).",
        "- **`query` (đóng vai trò từ khóa):** " + ", ".join(names) + " (µg/m³ trong file `_raw`).",
        "- **`geo`:** mã ISO 3166-2 của 63 tỉnh/thành (đơn vị trước sáp nhập 01/07/2025, giống Google Trends). "
        "Giá trị = nồng độ tại tỉnh lỵ. Cột `new_province` trong `demos/vn-air/provinces.csv` cho biết tỉnh mới (34).",
        "- **Thang đo trong `vn_air.csv.gz`:** 0–100 theo từng chất (min-max riêng mỗi chất trên toàn bộ tỉnh × thời gian), "
        "để các chất có đơn vị khác nhau (CO lớn hơn PM2.5 hàng chục lần) không lấn át nhau, "
        "nhưng vẫn giữ chênh lệch mức giữa các tỉnh (điều kiện cần cho khuếch tán).",
        "- **Từ khóa neo:** không cần (mọi chuỗi cùng đơn vị đo vật lý, không có chuẩn hóa theo truy vấn như Google Trends).",
        "", "| Chất | min (µg/m³) | max (µg/m³) |", "|---|---|---|",
        *[f"| {q} | {lo:.2f} | {hi:.2f} |" for q, (lo, hi) in stats.items()],
        "", "| Mã | Tỉnh/thành | Thuộc tỉnh mới (2025) | Vùng | Điểm lấy mẫu |", "|---|---|---|---|---|",
        *[f"| {r.geo} | {r.province} | {r.new_province} | {r.region} | {r.point} |" for r in prov_tbl.itertuples()],
        "", "**Lưu ý:** CAMS là dữ liệu *mô hình hóa + đồng hóa vệ tinh*, không phải số đo trạm quan trắc mặt đất.",
    ]
    (OUT / "vn_air.meta.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("Xong ->", OUT)


if __name__ == "__main__":
    main()

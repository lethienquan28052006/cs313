"""Dataset registry and tensor loading for the demo."""
from __future__ import annotations

import csv
import gzip
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from data_sources.airquality import OUT as AQ_PATH, POLLUTANTS
from data_sources.provinces import PROVINCES

ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class DatasetSpec:
    id: str
    title: str
    subtitle: str
    path: Path
    freq: str                 # "D" or "W"
    lc: int
    lf: int
    period: int
    dt: int
    normalize: str            # "per_keyword" or "full"
    live: bool                # can fetch new data
    unit: str
    source: str
    keywords: tuple           # (id, label)
    locations: tuple          # (id, name, lat, lon, region)
    rank_grid_dk: tuple = (1, 2, 3)
    rank_grid_dl: tuple = (2, 3, 4)
    rank_grid_ds: tuple = (0, 1, 2)
    min_ranks: tuple = (1, 1, 0)   # lower bounds for RankUpdate (dk, dl, ds)


ECOM_LOCATIONS = (
    ("VN", "Cả nước", 14.6, 108.1, "Cả nước"),
    ("VN-SG", "TP. Hồ Chí Minh", 10.776, 106.700, "Đông Nam Bộ"),
    ("VN-57", "Bình Dương (cũ)", 10.980, 106.650, "Đông Nam Bộ"),
    ("VN-22", "Nghệ An", 18.679, 105.681, "Bắc Trung Bộ"),
    ("VN-59", "Cà Mau", 9.177, 105.150, "Đồng bằng sông Cửu Long"),
)
ECOM_KEYWORDS = ("điều hòa", "tủ lạnh", "máy giặt", "điện thoại", "iphone", "vàng", "giá vàng")

DATASETS = {
    "airquality": DatasetSpec(
        id="airquality",
        title="Chất lượng không khí 34 tỉnh/thành",
        subtitle="Nồng độ trung bình ngày của 6 chất ô nhiễm — cập nhật được dữ liệu mới",
        path=AQ_PATH, freq="D", lc=84, lf=14, period=7, dt=7,
        normalize="per_keyword", live=True, unit="μg/m³",
        source="Open-Meteo Air Quality API (mô hình CAMS — dữ liệu mô hình hóa, không phải số đo trạm)",
        keywords=tuple((p[0], p[1]) for p in POLLUTANTS),
        locations=tuple(PROVINCES),
    ),
    "ecommerce": DatasetSpec(
        id="ecommerce",
        title="Mức quan tâm mua sắm (demo phụ)",
        subtitle="Google Trends theo tuần, 7 từ khóa × 5 vùng — phát lại dữ liệu lịch sử",
        path=ROOT / "data" / "processed" / "ecommerce_vn.csv.gz", freq="W", lc=104, lf=13,
        period=52, dt=4, normalize="full", live=False, unit="điểm Trends",
        source="Google Trends — tìm kiếm web (loại trừ News); bản ghép thang đo, xem ecommerce_vn.csv.gz.meta.md",
        keywords=tuple((k, k) for k in ECOM_KEYWORDS),
        locations=ECOM_LOCATIONS,
        # 104 x 7 x 5 is small, so MDL alone collapses to one group; keep the
        # paper's lower bound of 2 groups (its initial grid is dk, dl in [2, 4])
        rank_grid_dk=(2, 3), rank_grid_dl=(2, 3), rank_grid_ds=(0, 1, 2), min_ranks=(2, 2, 0),
    ),
}


@dataclass
class Tensor:
    spec: DatasetSpec
    dates: list               # ISO strings, length T
    raw: np.ndarray           # (T, K, L) original unit


def load_tensor(spec: DatasetSpec) -> Tensor:
    if not spec.path.exists():
        raise FileNotFoundError(f"{spec.path} not found")
    kidx = {k[0]: i for i, k in enumerate(spec.keywords)}
    lidx = {l[0]: i for i, l in enumerate(spec.locations)}
    values = {}
    with gzip.open(spec.path, "rt", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["query"] in kidx and row["geo"] in lidx:
                values[(row["date"], kidx[row["query"]], lidx[row["geo"]])] = float(row["volume"])
    dates = sorted({d for d, _, _ in values})
    tidx = {d: t for t, d in enumerate(dates)}
    raw = np.zeros((len(dates), len(kidx), len(lidx)))   # missing cells stay 0 (docs/interfaces.md)
    for (d, u, v), x in values.items():
        raw[tidx[d], u, v] = x
    return Tensor(spec, dates, raw)


def norm_constants(spec: DatasetSpec, raw: np.ndarray):
    """Min-max constants, shape (K,) each. Frozen at first precompute so live updates keep the scale."""
    if spec.normalize == "full":
        lo = np.full(raw.shape[1], raw.min())
        hi = np.full(raw.shape[1], raw.max())
    else:
        lo = raw.min(axis=(0, 2))
        hi = raw.max(axis=(0, 2))
    return lo, np.maximum(hi, lo + 1e-9)


def normalize(raw, lo, hi):
    return (raw - lo[None, :, None]) / (hi - lo)[None, :, None]

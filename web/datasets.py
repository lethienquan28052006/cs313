"""Dataset registry and tensor loading for the demo."""
from __future__ import annotations

import csv
import gzip
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from data_sources.airquality import OUT_DAILY, OUT_HOURLY, POLLUTANTS, UNIT as AQ_UNIT
from data_sources import covid
from data_sources.provinces import PROVINCES

ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class DatasetSpec:
    id: str
    short: str                # label of the dataset switch
    title: str
    subtitle: str
    path: Path
    freq: str                 # "H", "D" or "W"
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
    time_scale: int = 1            # observation steps per ODE time unit
    map_view: str = "vn"           # "vn" or "world"
    noun: str = "mức quan tâm"      # word used in the generated sentences
    start_at: str = ""             # step the UI opens on (replay datasets); latest when empty


ECOM_LOCATIONS = (
    ("VN", "Cả nước", 14.6, 108.1, "Cả nước"),
    ("VN-SG", "TP. Hồ Chí Minh", 10.776, 106.700, "Đông Nam Bộ"),
    ("VN-57", "Bình Dương (cũ)", 10.980, 106.650, "Đông Nam Bộ"),
    ("VN-22", "Nghệ An", 18.679, 105.681, "Bắc Trung Bộ"),
    ("VN-59", "Cà Mau", 9.177, 105.150, "Đồng bằng sông Cửu Long"),
)
ECOM_KEYWORDS = ("điều hòa", "tủ lạnh", "máy giặt", "điện thoại", "iphone", "vàng", "giá vàng")

AQ_SOURCE = "Open-Meteo Air Quality API (mô hình CAMS ~0,4° — dữ liệu mô hình hóa, không phải số đo trạm)"
AQ_KEYWORDS = tuple((p[0], p[1]) for p in POLLUTANTS)

DATASETS = {
    "aq_hourly": DatasetSpec(
        id="aq_hourly", short="Không khí · theo giờ",
        title="Chất lượng không khí theo giờ · 63 tỉnh",
        subtitle="6 chất ô nhiễm mỗi giờ, cửa sổ 14 ngày, dự báo 48 giờ, chu kỳ ngày–đêm 24h",
        path=OUT_HOURLY, freq="H", lc=336, lf=48, period=24, dt=12,
        normalize="per_keyword", live=True, unit=AQ_UNIT, source=AQ_SOURCE,
        keywords=AQ_KEYWORDS, locations=tuple(PROVINCES), noun="nồng độ",
        rank_grid_dk=(1, 2, 3), rank_grid_dl=(2, 3, 4), rank_grid_ds=(1, 2), time_scale=6,
    ),
    "aq_daily": DatasetSpec(
        id="aq_daily", short="Không khí · theo ngày",
        title="Chất lượng không khí theo ngày · 63 tỉnh",
        subtitle="Trung bình ngày từ 08/2022, cửa sổ 12 tuần, dự báo 14 ngày — xu hướng và regime dài hạn",
        path=OUT_DAILY, freq="D", lc=84, lf=14, period=7, dt=7,
        normalize="per_keyword", live=True, unit=AQ_UNIT, source=AQ_SOURCE,
        keywords=AQ_KEYWORDS, locations=tuple(PROVINCES), noun="nồng độ",
    ),
    "covid": DatasetSpec(
        id="covid", short="COVID-19 · 48 nước",
        title="COVID-19 · 48 quốc gia (dataset của paper)",
        subtitle="Ca mắc và tử vong mới mỗi ngày 2020–2022, cấu hình như paper: cửa sổ 56 ngày, dự báo 7/14/21 ngày",
        path=covid.OUT, freq="D", lc=56, lf=21, period=7, dt=7,
        # each country on its own [0, 1] scale so that wave timing, not country size, drives the groups
        normalize="each", live=False, unit="ca/ngày",
        source="Google COVID-19 Open Data (CC BY 4.0) — cùng nguồn với dataset COVID-19 của paper; phát lại dữ liệu lịch sử",
        keywords=tuple(covid.KEYS), locations=tuple(covid.COUNTRIES), map_view="world", noun="số ca",
        start_at="2021-07-20",
        # MDL alone often collapses to a single country group, which leaves nothing
        # to show on the diffusion map; keep at least 2 groups as for ecommerce
        rank_grid_dk=(2,), rank_grid_dl=(2, 3, 4), rank_grid_ds=(0, 1, 2), min_ranks=(1, 2, 0),
    ),
    "ecommerce": DatasetSpec(
        id="ecommerce", short="Mua sắm · Trends",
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
    """Min-max constants of shape (K, L), frozen at first precompute so live updates keep the scale.

    ``full``: one range for the whole tensor (reference code, scale="full");
    ``per_keyword``: one range per keyword; ``each``: one range per (keyword, location)
    series (reference code, scale="each").
    """
    K, L = raw.shape[1:]
    if spec.normalize == "full":
        lo, hi = np.full((K, L), raw.min()), np.full((K, L), raw.max())
    elif spec.normalize == "each":
        lo, hi = raw.min(axis=0), raw.max(axis=0)
    else:
        lo = np.repeat(raw.min(axis=(0, 2))[:, None], L, axis=1)
        hi = np.repeat(raw.max(axis=(0, 2))[:, None], L, axis=1)
    return lo, np.maximum(hi, lo + 1e-9)


def as_kl(a: np.ndarray, L: int) -> np.ndarray:
    """Constants saved by older versions have shape (K,); broadcast them to (K, L)."""
    a = np.asarray(a, dtype=float)
    return np.repeat(a[:, None], L, axis=1) if a.ndim == 1 else a


def normalize(raw, lo, hi):
    return (raw - lo[None]) / (hi - lo)[None]

"""Dataset registry and tensor loading for the demo."""
from __future__ import annotations

import csv
import gzip
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from data_sources.airquality import OUT_DAILY, OUT_HOURLY, POLLUTANTS, UNIT as AQ_UNIT
from data_sources import covid, disease_trends
from data_sources.provinces import PROVINCES
from data_sources.crypto import ASSETS as CRYPTO_ASSETS, METRICS as CRYPTO_METRICS, OUT as CRYPTO_OUT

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
    date_from: str = ""            # inclusive ISO cutoff for static source snapshots
    date_to: str = ""              # inclusive ISO cutoff for static source snapshots
    sum_duplicates: bool = False   # upstream Google Trends files group duplicate keys by sum
    horizons: tuple = ()           # optional explicit UI horizons; empty keeps frequency defaults
    default_h: int = 0             # optional default horizon; 0 keeps current third-choice behavior
    window_time: bool = False      # ODE rate bounds per window like the reference code (dtracker.model.rate_bounds)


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
    "vn_air": DatasetSpec(
        id="vn_air", short="Không khí · theo tuần",
        title="Chất lượng không khí theo tuần · 63 tỉnh",
        subtitle="224 tuần × 5 chất × 63 tỉnh, cửa sổ 2 năm, dự báo 13 tuần — phát lại dữ liệu lịch sử",
        path=ROOT / "data" / "processed" / "vn_air_raw.csv.gz", freq="W", lc=104, lf=13,
        period=52, dt=4, normalize="per_keyword", live=False, unit=AQ_UNIT,
        source=AQ_SOURCE + "; snapshot demo/vn-air-quality",
        keywords=(("CO", "CO"), ("NO2", "NO₂"), ("O3", "O₃"), ("PM10", "PM10"), ("PM2.5", "PM2.5")),
        locations=tuple(PROVINCES), noun="nồng độ",
        rank_grid_dk=(2, 3), rank_grid_dl=(2, 3, 4), rank_grid_ds=(0, 1, 2), min_ranks=(1, 2, 0),
    ),
    "device": DatasetSpec(
        id="device", short="Thiết bị · Trends",
        title="Thiết bị · mức quan tâm Google Trends",
        subtitle="Dataset gốc của tác giả: 678 tuần × 8 thiết bị × 48 quốc gia (2010–2022), dự báo 13/26/39 tuần",
        path=ROOT / "data" / "processed" / "device.csv.gz", freq="W", lc=104, lf=39,
        period=52, dt=4, normalize="full", live=False, unit="điểm Trends",
        source="D-Tracker authors · Google Trends · device.csv.gz (2010–2022, phát lại dữ liệu lịch sử)",
        keywords=tuple((k, k) for k in ("Apple Watch", "Fitbit", "Galaxy", "Google Pixel", "MacBook", "Xperia", "iPad", "iPhone")),
        locations=tuple(covid.COUNTRIES), map_view="world", noun="mức quan tâm",
        rank_grid_dk=(2, 3, 4), rank_grid_dl=(2, 3, 4), rank_grid_ds=(0, 1, 2, 3, 4), min_ranks=(2, 2, 0),
        date_from="2010-01-01", date_to="2022-12-31", sum_duplicates=True,
        horizons=(1, 4, 8, 13, 26, 39), default_h=13,
    ),
    "pythonlib": DatasetSpec(
        id="pythonlib", short="Thư viện Python · Trends",
        title="Thư viện Python · mức quan tâm Google Trends",
        subtitle="Dataset gốc của tác giả: 678 tuần × 7 thư viện × 48 quốc gia (2010–2022), dự báo 13/26/39 tuần",
        path=ROOT / "data" / "processed" / "pythonlib.csv.gz", freq="W", lc=104, lf=39,
        period=52, dt=4, normalize="full", live=False, unit="điểm Trends",
        source="D-Tracker authors · Google Trends · pythonlib.csv.gz (2010–2022, phát lại dữ liệu lịch sử)",
        keywords=tuple((k, k) for k in ("matplotlib", "numpy", "pandas", "pytorch", "scipy", "sklearn", "tensorflow")),
        locations=tuple(covid.COUNTRIES), map_view="world", noun="mức quan tâm",
        rank_grid_dk=(2, 3, 4), rank_grid_dl=(2, 3, 4), rank_grid_ds=(0, 1, 2, 3, 4), min_ranks=(2, 2, 0),
        date_from="2010-01-01", date_to="2022-12-31", sum_duplicates=True,
        horizons=(1, 4, 8, 13, 26, 39), default_h=13,
    ),
    "programming": DatasetSpec(
        id="programming", short="Lập trình · Trends",
        title="Lập trình · mức quan tâm Google Trends",
        subtitle="Dataset gốc của tác giả: 678 tuần × 9 ngôn ngữ/công nghệ × 48 quốc gia (2010–2022), dự báo 13/26/39 tuần",
        path=ROOT / "data" / "processed" / "programming.csv.gz", freq="W", lc=104, lf=39,
        period=52, dt=4, normalize="full", live=False, unit="điểm Trends",
        source="D-Tracker authors · Google Trends · programming.csv.gz (2010–2022, phát lại dữ liệu lịch sử)",
        keywords=tuple((k, k) for k in ("CSS", "HTML", "Java", "JavaScript", "PHP", "Ruby", "SQL", "python", "swift")),
        locations=tuple(covid.COUNTRIES), map_view="world", noun="mức quan tâm",
        rank_grid_dk=(2, 3, 4), rank_grid_dl=(2, 3, 4), rank_grid_ds=(0, 1, 2, 3, 4), min_ranks=(2, 2, 0),
        date_from="2010-01-01", date_to="2022-12-31", sum_duplicates=True,
        horizons=(1, 4, 8, 13, 26, 39), default_h=13,
    ),
    "chatapp": DatasetSpec(
        id="chatapp", short="Mạng xã hội · Trends",
        title="Mạng xã hội · mức quan tâm Google Trends",
        subtitle="Dataset gốc của tác giả: 678 tuần × 8 ứng dụng × 48 quốc gia (2010–2022), dự báo 13/26/39 tuần",
        path=ROOT / "data" / "processed" / "chatapp.csv.gz", freq="W", lc=104, lf=39,
        period=52, dt=4, normalize="full", live=False, unit="điểm Trends",
        source="D-Tracker authors · Google Trends · chatapp.csv.gz (2010–2022, phát lại dữ liệu lịch sử)",
        keywords=tuple((k, k) for k in ("facebook", "instagram", "slack", "snapchat", "tiktok", "twitter", "viber", "whatsapp")),
        locations=tuple(covid.COUNTRIES), map_view="world", noun="mức quan tâm",
        rank_grid_dk=(2, 3, 4), rank_grid_dl=(2, 3, 4), rank_grid_ds=(0, 1, 2, 3, 4), min_ranks=(2, 2, 0),
        date_from="2010-01-01", date_to="2022-12-31", sum_duplicates=True,
        horizons=(1, 4, 8, 13, 26, 39), default_h=13,
    ),
    "crypto": DatasetSpec(
        id="crypto", short="Crypto · 5 phút",
        title="Crypto Narrative Radar · nhóm coin và xu hướng 5 phút",
        subtitle="15 coin × giá/volume/số giao dịch · nhóm chủ đề và nhóm tự học · không gợi ý giao dịch",
        path=CRYPTO_OUT, freq="5m", lc=576, lf=12,
        period=288, dt=1, normalize="max_each", live=True, unit="đơn vị gốc",
        source="Binance Spot public klines · 15 cặp USDT · dữ liệu 5 phút đã đóng",
        keywords=CRYPTO_METRICS,
        locations=tuple((asset, label, None, None, narrative) for asset, label, narrative in CRYPTO_ASSETS),
        map_view="network", noun="tín hiệu",
        rank_grid_dk=(1, 2, 3), rank_grid_dl=(2, 3, 4), rank_grid_ds=(0, 1, 2), min_ranks=(1, 2, 0),
        time_scale=12, horizons=(1, 3, 6, 12), default_h=6,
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
    "disease": DatasetSpec(
        id="disease", short="Dịch bệnh · Trends",
        title="Mức quan tâm dịch bệnh · 48 quốc gia",
        subtitle="Google Trends theo tuần (topic, mọi ngôn ngữ): 9 bệnh truyền nhiễm × 48 quốc gia của paper, "
                 "từ 06/2017, cửa sổ 2 năm, dự báo 13/26/39 tuần",
        path=disease_trends.OUT, freq="W", lc=104, lf=39, period=52, dt=4,
        # one [0, 1] range per disease, shared by all countries (each country is already on its
        # own 0..100 Trends scale).  "each" stretched near-empty series (mpox before 2022, China)
        # into 0/1 noise and MDL then dropped the seasonal component in every window; with
        # per_keyword MDL keeps d_s = 2 on both the first and a mid-stream window.
        normalize="per_keyword", live=False, unit="điểm Trends",
        source="Google Trends · tìm kiếm web theo topic (Knowledge Graph), ghép 2 cửa sổ 5 năm; "
               "xem disease_trends.csv.gz.meta.md",
        keywords=disease_trends.KEYWORDS, locations=tuple(covid.COUNTRIES), map_view="world",
        noun="mức quan tâm",
        rank_grid_dk=(2, 3, 4), rank_grid_dl=(2, 3, 4), rank_grid_ds=(0, 1, 2, 3), min_ranks=(2, 2, 0),
        horizons=(1, 4, 8, 13, 26, 39), default_h=13,
        # the reference code's time scale: the whole window is one ODE time unit, so a
        # 39-week forecast can grow by at most e^(2*38/103) ~ 2x instead of exploding
        window_time=True,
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
            if (row["query"] in kidx and row["geo"] in lidx
                    and (not spec.date_from or row["date"] >= spec.date_from)
                    and (not spec.date_to or row["date"] <= spec.date_to)):
                key = (row["date"], kidx[row["query"]], lidx[row["geo"]])
                if spec.sum_duplicates:
                    values[key] = values.get(key, 0.0) + float(row["volume"])
                else:
                    values[key] = float(row["volume"])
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
    if spec.normalize == "max_each":
        # Live causal scale: zero baseline and only the first known window's max.
        # Later drops remain non-negative; later highs may exceed 1 and are not clipped.
        lo = np.zeros((K, L))
        hi = np.maximum(raw[:spec.lc].max(axis=0), 1e-9)
    elif spec.normalize == "full":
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

"""Fidelity contracts for the original D-Tracker Google Trends datasets."""
import datetime as dt

import numpy as np
from fastapi.testclient import TestClient

from web.datasets import DATASETS, load_tensor
from web.server import app

client = TestClient(app)

AUTHOR_COUNTRY_IDS = {
    "AE", "AR", "AT", "AU", "BD", "BE", "BR", "CA", "CH", "CL", "CN", "CO",
    "CZ", "DE", "DK", "EG", "ES", "FI", "FR", "GB", "ID", "IE", "IL", "IN",
    "IQ", "IR", "IT", "JP", "KR", "MX", "MY", "NG", "NL", "NO", "PH", "PK",
    "PL", "PT", "RO", "RU", "SA", "SE", "TH", "TR", "TW", "US", "VN", "ZA",
}


def test_device_filtered_tensor_and_duplicate_sums_match_upstream():
    assert "device" in DATASETS
    spec = DATASETS["device"]
    assert (spec.freq, spec.lc, spec.lf, spec.period, spec.dt) == ("W", 104, 39, 52, 4)
    assert spec.normalize == "full" and spec.live is False and spec.map_view == "world"
    assert spec.horizons == (1, 4, 8, 13, 26, 39) and spec.default_h == 13
    assert tuple(k[0] for k in spec.keywords) == (
        "Apple Watch", "Fitbit", "Galaxy", "Google Pixel", "MacBook", "Xperia", "iPad", "iPhone",
    )
    assert len(spec.locations) == 48 and {location[0] for location in spec.locations} == AUTHOR_COUNTRY_IDS

    tensor = load_tensor(spec)
    assert tensor.raw.shape == (678, 8, 48)
    assert tensor.dates[0] == "2010-01-03" and tensor.dates[-1] == "2022-12-25"
    assert np.isfinite(tensor.raw).all()

    keyword = next(i for i, item in enumerate(spec.keywords) if item[0] == "Fitbit")
    us = next(i for i, location in enumerate(spec.locations) if location[0] == "US")
    week = tensor.dates.index("2012-09-02")
    assert tensor.raw[week, keyword, us] == 180.5171899301617 * 2


def test_device_api_state_and_all_paper_horizons():
    discovered = {item["id"]: item for item in client.get("/api/datasets").json()}
    assert discovered["device"]["ready"] is True and discovered["device"]["live"] is False

    response = client.get("/api/device/meta")
    assert response.status_code == 200, response.text
    meta = response.json()
    assert meta["n_dates"] == 678 and len(meta["keywords"]) == 8 and len(meta["locations"]) == 48
    assert meta["horizons"] == [1, 4, 8, 13, 26, 39] and meta["default_h"] == 13
    assert meta["live"] is False and meta["freq"] == "W" and meta["lf"] == 39
    assert meta["steps"] and meta["regimes"]

    response = client.get("/api/device/step/-1?kw=7&loc=0&h=26")
    assert response.status_code == 200, response.text
    detail = response.json()
    assert detail["horizon"] == 26 and len(detail["map"]) == 48
    assert len(detail["series"]["fit"]) == 104 and len(detail["series"]["forecast"]) == 39
    assert len(detail["series"]["dates"]) == 104 + 39
    start = dt.date.fromisoformat(detail["window"][1])
    horizon = dt.date.fromisoformat(detail["horizon_date"])
    assert (horizon - start).days == 26 * 7
    assert all(np.isfinite(point["now"]) for point in detail["map"])


def test_pythonlib_filtered_tensor_and_duplicate_sums_match_upstream():
    assert "pythonlib" in DATASETS
    spec = DATASETS["pythonlib"]
    assert (spec.freq, spec.lc, spec.lf, spec.period, spec.dt) == ("W", 104, 39, 52, 4)
    assert spec.normalize == "full" and spec.live is False
    assert tuple(k[0] for k in spec.keywords) == ("matplotlib", "numpy", "pandas", "pytorch", "scipy", "sklearn", "tensorflow")
    assert len(spec.locations) == 48 and {location[0] for location in spec.locations} == AUTHOR_COUNTRY_IDS

    tensor = load_tensor(spec)
    assert tensor.raw.shape == (678, 7, 48)
    assert tensor.dates[0] == "2010-01-03" and tensor.dates[-1] == "2022-12-25"
    assert np.isfinite(tensor.raw).all()
    pandas = next(i for i, item in enumerate(spec.keywords) if item[0] == "pandas")
    us = next(i for i, location in enumerate(spec.locations) if location[0] == "US")
    week = tensor.dates.index("2012-08-19")
    assert tensor.raw[week, pandas, us] == 158.3414683489694 * 2


def assert_author_api(dataset, keyword_count):
    discovered = {item["id"]: item for item in client.get("/api/datasets").json()}
    assert discovered[dataset]["ready"] is True and discovered[dataset]["live"] is False
    response = client.get(f"/api/{dataset}/meta")
    assert response.status_code == 200, response.text
    meta = response.json()
    assert meta["n_dates"] == 678 and len(meta["keywords"]) == keyword_count and len(meta["locations"]) == 48
    assert meta["horizons"] == [1, 4, 8, 13, 26, 39] and meta["default_h"] == 13
    assert meta["lf"] == 39 and meta["steps"] and meta["regimes"]

    response = client.get(f"/api/{dataset}/step/-1?kw=0&loc=0&h=39")
    assert response.status_code == 200, response.text
    detail = response.json()
    assert detail["horizon"] == 39 and len(detail["map"]) == 48
    assert len(detail["series"]["fit"]) == 104 and len(detail["series"]["forecast"]) == 39
    start = dt.date.fromisoformat(detail["window"][1])
    horizon = dt.date.fromisoformat(detail["horizon_date"])
    assert (horizon - start).days == 39 * 7
    assert all(np.isfinite(point["now"]) for point in detail["map"])


def test_pythonlib_api_state_and_all_paper_horizons():
    assert_author_api("pythonlib", 7)


def test_programming_filtered_tensor_and_nonidentical_duplicate_sums():
    assert "programming" in DATASETS
    spec = DATASETS["programming"]
    assert (spec.freq, spec.lc, spec.lf, spec.period, spec.dt) == ("W", 104, 39, 52, 4)
    assert spec.normalize == "full" and spec.live is False
    assert tuple(k[0] for k in spec.keywords) == (
        "CSS", "HTML", "Java", "JavaScript", "PHP", "Ruby", "SQL", "python", "swift",
    )
    assert len(spec.locations) == 48 and {location[0] for location in spec.locations} == AUTHOR_COUNTRY_IDS

    tensor = load_tensor(spec)
    assert tensor.raw.shape == (678, 9, 48)
    assert tensor.dates[0] == "2010-01-03" and tensor.dates[-1] == "2022-12-25"
    assert np.isfinite(tensor.raw).all()
    php = next(i for i, item in enumerate(spec.keywords) if item[0] == "PHP")
    us = next(i for i, location in enumerate(spec.locations) if location[0] == "US")
    week = tensor.dates.index("2013-01-27")
    assert tensor.raw[week, php, us] == 1568.6529854612409 + 1568.6529877753992


def test_programming_api_state_and_all_paper_horizons():
    assert_author_api("programming", 9)


def test_chatapp_filtered_tensor_uses_upstream_order_and_summing_path():
    assert "chatapp" in DATASETS
    spec = DATASETS["chatapp"]
    assert (spec.freq, spec.lc, spec.lf, spec.period, spec.dt) == ("W", 104, 39, 52, 4)
    assert spec.normalize == "full" and spec.live is False and spec.sum_duplicates is True
    assert tuple(k[0] for k in spec.keywords) == (
        "facebook", "instagram", "slack", "snapchat", "tiktok", "twitter", "viber", "whatsapp",
    )
    assert len(spec.locations) == 48 and {location[0] for location in spec.locations} == AUTHOR_COUNTRY_IDS

    tensor = load_tensor(spec)
    assert tensor.raw.shape == (678, 8, 48)
    assert tensor.dates[0] == "2010-01-03" and tensor.dates[-1] == "2022-12-25"
    assert np.isfinite(tensor.raw).all()


def test_chatapp_api_state_and_all_paper_horizons():
    assert_author_api("chatapp", 8)

"""Crypto tensor, causal normalization and five-minute API contracts."""
import datetime as dt
from dataclasses import replace

import numpy as np
from fastapi.testclient import TestClient

from data_sources.crypto import ASSET_IDS, METRIC_IDS
from web.datasets import DATASETS, load_tensor, norm_constants, normalize
from web.interpret import future_dates
from web.server import app

client = TestClient(app)


def test_crypto_catalog_tensor_and_nullable_geography():
    assert "crypto" in DATASETS
    spec = DATASETS["crypto"]
    assert (spec.freq, spec.lc, spec.lf, spec.period, spec.dt, spec.time_scale) == ("5m", 576, 12, 288, 1, 12)
    assert spec.normalize == "max_each" and spec.live is True and spec.map_view == "network"
    assert spec.horizons == (1, 3, 6, 12) and spec.default_h == 6
    assert tuple(item[0] for item in spec.keywords) == METRIC_IDS
    assert tuple(item[0] for item in spec.locations) == ASSET_IDS
    assert all(location[2] is None and location[3] is None for location in spec.locations)

    tensor = load_tensor(spec)
    assert tensor.raw.shape == (len(tensor.dates), 3, 15)
    assert len(tensor.dates) >= 864
    assert np.isfinite(tensor.raw).all() and (tensor.raw >= 0).all()
    stamps = [dt.datetime.fromisoformat(value) for value in tensor.dates]
    assert all(b - a == dt.timedelta(minutes=5) for a, b in zip(stamps, stamps[1:]))


def test_five_minute_future_dates():
    assert future_dates("2026-11-29T12:00", 4, "5m") == [
        "2026-11-29T12:05", "2026-11-29T12:10", "2026-11-29T12:15", "2026-11-29T12:20",
    ]


def test_causal_max_each_ignores_future_and_allows_new_highs():
    spec = replace(DATASETS["vn_air"], lc=2, normalize="max_each")
    raw = np.array([[[2.0]], [[4.0]], [[100.0]]])
    lo, hi = norm_constants(spec, raw)
    np.testing.assert_array_equal(lo, np.zeros((1, 1)))
    np.testing.assert_array_equal(hi, np.array([[4.0]]))
    scaled = normalize(raw, lo, hi)
    assert scaled[2, 0, 0] == 25.0
    assert (scaled >= 0).all()


def test_low_price_raw_values_keep_precision_in_step_and_full_series():
    spec = DATASETS["crypto"]
    tensor = load_tensor(spec)
    pepe = next(i for i, item in enumerate(spec.locations) if item[0] == "PEPE")
    first = client.get("/api/crypto/step/0?kw=0&loc=%d&h=6" % pepe)
    assert first.status_code == 200, first.text
    detail = first.json()
    expected = tensor.raw[1, 0, pepe]
    assert 0 < expected < 0.01
    assert detail["series"]["actual"][:12] == tensor.raw[1:13, 0, pepe].tolist()
    assert detail["series"]["actual"][0] == expected

    series = client.get(f"/api/crypto/series?kw=0&loc={pepe}&h=6").json()
    assert series["values"][:12] == tensor.raw[:12, 0, pepe].tolist()
    assert any(0 < value < 0.01 for value in series["values"])


def test_crypto_api_ready_and_six_step_horizon_is_thirty_minutes():
    discovered = {item["id"]: item for item in client.get("/api/datasets").json()}
    assert discovered["crypto"]["ready"] is True and discovered["crypto"]["live"] is True
    meta = client.get("/api/crypto/meta").json()
    assert meta["n_dates"] >= 864 and len(meta["keywords"]) == 3 and len(meta["locations"]) == 15
    assert meta["horizons"] == [1, 3, 6, 12] and meta["default_h"] == 6
    assert len(meta["steps"]) == meta["n_dates"] - meta["lc"]

    response = client.get("/api/crypto/step/-1?kw=0&loc=0&h=6")
    assert response.status_code == 200, response.text
    detail = response.json()
    assert detail["horizon"] == 6 and len(detail["map"]) == 15
    assert len(detail["series"]["fit"]) == 576 and len(detail["series"]["forecast"]) == 12
    start = dt.datetime.fromisoformat(detail["window"][1])
    target = dt.datetime.fromisoformat(detail["horizon_date"])
    assert target - start == dt.timedelta(minutes=30)
    assert all(point["lat"] is None and point["lon"] is None for point in detail["map"])

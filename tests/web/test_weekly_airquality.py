"""The imported weekly air-quality snapshot and its pipeline contracts."""
import csv
import gzip
import math

import numpy as np
import pytest
from fastapi.testclient import TestClient

from web.datasets import DATASETS, load_tensor, norm_constants, normalize
from web.server import app

client = TestClient(app)


def test_weekly_registry_loads_the_original_raw_tensor():
    assert "vn_air" in DATASETS
    spec = DATASETS["vn_air"]
    assert (spec.freq, spec.lc, spec.lf, spec.period, spec.dt) == ("W", 104, 13, 52, 4)
    assert spec.normalize == "per_keyword" and spec.live is False
    assert tuple(k[0] for k in spec.keywords) == ("CO", "NO2", "O3", "PM10", "PM2.5")

    tensor = load_tensor(spec)
    assert tensor.raw.shape == (224, 5, 63)
    assert tensor.dates[0] == "2022-08-08" and tensor.dates[-1] == "2026-11-16"
    assert np.isfinite(tensor.raw).all()
    lai_chau = next(i for i, location in enumerate(spec.locations) if location[0] == "VN-01")
    assert tensor.raw[0, 0, lai_chau] == pytest.approx(204.357)


def test_pipeline_reproduces_the_source_normalized_snapshot():
    assert "vn_air" in DATASETS
    spec = DATASETS["vn_air"]
    tensor = load_tensor(spec)
    actual = normalize(tensor.raw, *norm_constants(spec, tensor.raw))

    expected_100 = np.zeros_like(tensor.raw)
    tidx = {date: i for i, date in enumerate(tensor.dates)}
    kidx = {key[0]: i for i, key in enumerate(spec.keywords)}
    lidx = {location[0]: i for i, location in enumerate(spec.locations)}
    with gzip.open(spec.path.with_name("vn_air.csv.gz"), "rt", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            expected_100[tidx[row["date"]], kidx[row["query"]], lidx[row["geo"]]] = float(row["volume"])

    np.testing.assert_allclose(actual, expected_100 / 100.0, rtol=0, atol=5.1e-7)


def test_weekly_dataset_is_ready_and_truthful_in_meta():
    discovered = {item["id"]: item for item in client.get("/api/datasets").json()}
    assert "vn_air" in discovered
    assert discovered["vn_air"]["ready"] is True
    assert discovered["vn_air"]["live"] is False

    response = client.get("/api/vn_air/meta")
    assert response.status_code == 200, response.text
    meta = response.json()
    assert meta["live"] is False and meta["unit"] == "μg/m³"
    assert (meta["freq"], meta["lc"], meta["lf"], meta["period"], meta["dt"]) == ("W", 104, 13, 52, 4)
    assert meta["n_dates"] == 224 and len(meta["keywords"]) == 5 and len(meta["locations"]) == 63
    assert [keyword["id"] for keyword in meta["keywords"]] == ["CO", "NO2", "O3", "PM10", "PM2.5"]
    assert meta["steps"] and meta["regimes"]
    assert all(s["mae"] is None or math.isfinite(s["mae"]) for s in meta["steps"])


def test_weekly_detail_and_series_keep_weekly_shapes_and_physical_values():
    response = client.get("/api/vn_air/step/-1?kw=0&loc=0&h=13")
    assert response.status_code == 200, response.text
    detail = response.json()
    series = detail["series"]
    assert len(series["dates"]) == 104 + 13 and len(series["fit"]) == 104 and len(series["forecast"]) == 13
    assert len(detail["map"]) == 63 and detail["sentences"]
    assert all(math.isfinite(point["now"]) for point in detail["map"])
    assert max(point["now"] for point in detail["map"]) > 1

    response = client.get("/api/vn_air/series?kw=0&loc=0&h=13")
    assert response.status_code == 200, response.text
    history = response.json()
    assert len(history["dates"]) == len(history["values"]) == 224
    assert history["rolling"] and all(math.isfinite(item["value"]) for item in history["rolling"])
    assert all(math.isfinite(value) for value in history["values"])

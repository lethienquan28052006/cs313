"""Deterministic crypto network and observed-group-trend contracts."""
import numpy as np
from fastapi.testclient import TestClient

from web.datasets import DATASETS, load_tensor
from web.network import network_layout
from web.server import app

client = TestClient(app)


def test_network_layout_is_deterministic_and_narrative_columns_are_not_geography():
    spec = DATASETS["crypto"]
    groups = [
        {"id": 0, "members": [0, 2], "label": "BTC/SOL"},
        {"id": 1, "members": [1, 14], "label": "ETH/AAVE"},
    ]
    first = network_layout(spec, groups)
    assert first == network_layout(spec, groups)
    assert len(first["nodes"]) == 15 and len(first["hubs"]) == 2
    assert [item["label"] for item in first["narratives"]] == ["Core", "Layer-1", "AI", "Meme", "DeFi"]
    assert first["nodes"][0]["x"] == first["nodes"][1]["x"] == 0
    assert first["nodes"][2]["x"] == 1
    assert first["hubs"][0]["x"] == 0.5
    assert all(np.isfinite([node["x"], node["y"]]).all() for node in first["nodes"])
    assert all(np.isfinite([hub["x"], hub["y"]]).all() for hub in first["hubs"])


def test_crypto_detail_has_network_and_zero_flux_emits_no_arrows(monkeypatch):
    import web.interpret as interpretation

    monkeypatch.setattr(interpretation, "flux", lambda w, D: np.zeros_like(D))
    response = client.get("/api/crypto/step/-1?kw=0&loc=0&h=6")
    assert response.status_code == 200, response.text
    detail = response.json()
    assert detail["arrows"] == []
    assert len(detail["network"]["nodes"]) == 15
    assert len(detail["network"]["hubs"]) == detail["ranks"][1]
    assert all(point["lat"] is None and point["lon"] is None for point in detail["map"])


def test_group_trend_uses_only_observed_close_prices_before_cutoff():
    spec = DATASETS["crypto"]
    tensor = load_tensor(spec)
    meta = client.get("/api/crypto/meta").json()
    cutoff = meta["steps"][0]["t"]
    detail = client.get("/api/crypto/step/0?kw=0&loc=0&h=6").json()
    learned_group = detail["map"][0]["group"]
    members = detail["loc_groups"][learned_group]["members"]

    response = client.get("/api/crypto/group_series?i=0&loc=0&lookback=12")
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["dates"] == tensor.dates[cutoff - 12:cutoff]
    assert result["group"] == learned_group
    assert result["metric"] == "close_price" and result["rebased_to"] == 100
    assert len(result["series"]) == len(members)
    by_loc = {item["loc"]: item for item in result["series"]}
    assert set(by_loc) == set(members)
    for loc, item in by_loc.items():
        expected = tensor.raw[cutoff - 12:cutoff, 0, loc]
        np.testing.assert_allclose(item["raw"], expected)
        np.testing.assert_allclose(item["rebased"], expected / expected[0] * 100)
        assert item["rebased"][0] == 100
        assert item["name"] == spec.locations[loc][1]

"""Read-only saved-regime A/D tensor API contract."""
import hashlib

import numpy as np
from fastapi.testclient import TestClient

from web import store
from web.server import app

client = TestClient(app)


def expected_members(model):
    factors = np.asarray(model["Wloc"], dtype=float)
    normalized = factors / (factors.max(axis=1, keepdims=True) + 1e-12)
    assignments = np.argmax(normalized, axis=0)
    members = []
    for group in range(factors.shape[0]):
        selected = [int(v) for v in np.nonzero(assignments == group)[0]]
        selected.sort(key=lambda v: -normalized[group, v])
        members.append(selected)
    return members


def test_regime_endpoint_returns_saved_model_not_step_window():
    bundle = store.load("crypto")
    assert bundle is not None and len(bundle["stream"].regimes) >= 2
    before = hashlib.sha256(store.state_path("crypto").read_bytes()).hexdigest()

    for endpoint in (0, -1):
        selected = endpoint if endpoint >= 0 else len(bundle["stream"].regimes) - 1
        saved = bundle["stream"].regimes[selected]
        response = client.get(f"/api/crypto/regime/{endpoint}")
        assert response.status_code == 200, response.text
        result = response.json()
        assert result["id"] == selected and result["model_kind"] == "active_regime"
        assert result["ranks"] == [saved.model["dk"], saved.model["dl"], saved.model["ds"]]
        assert result["start"] == bundle["dates"][saved.start]
        assert result["end"] == bundle["dates"][min(saved.end, len(bundle["dates"])) - 1]

        A = np.asarray(saved.model["A"])
        D = np.asarray(saved.model["D"])
        assert result["A"] == saved.model["A"] and result["D"] == saved.model["D"]
        assert np.asarray(result["A"]).shape == A.shape
        assert np.asarray(result["D"]).shape == D.shape
        assert np.isfinite(result["A"]).all() and np.isfinite(result["D"]).all()
        assert (np.asarray(result["D"]) >= 0).all()
        for i in range(D.shape[0]):
            np.testing.assert_allclose(np.asarray(result["D"])[i].diagonal(), 0, atol=1e-12)
        assert len(result["key_groups"]) == A.shape[0]
        assert len(result["loc_groups"]) == D.shape[1]
        assert [group["members"] for group in result["loc_groups"]] == expected_members(saved.model)

    assert client.get("/api/crypto/regime/999999").status_code == 404
    assert client.get("/api/crypto/regime/-2").status_code == 404
    after = hashlib.sha256(store.state_path("crypto").read_bytes()).hexdigest()
    assert after == before

"""API contract tests on the committed ecommerce state (no network)."""
import pytest
from fastapi.testclient import TestClient

from web import store
from web.server import app

pytestmark = pytest.mark.skipif(not store.state_path("ecommerce").exists(),
                                reason="run `python -m web.store ecommerce` first")
client = TestClient(app)


def test_meta_and_steps():
    m = client.get("/api/ecommerce/meta").json()
    assert m["lc"] == 104 and len(m["keywords"]) == 7 and len(m["locations"]) == 5
    assert m["steps"] and m["regimes"]
    assert all(s["mae"] is None or s["mae"] >= 0 for s in m["steps"])


def test_step_detail_shapes():
    d = client.get("/api/ecommerce/step/-1?kw=1&loc=2&h=4").json()
    s = d["series"]
    assert len(s["dates"]) == 104 + 13 and len(s["forecast"]) == 13 and len(s["fit"]) == 104
    assert len(d["map"]) == 5 and d["sentences"]
    dk, dl, _ = d["ranks"]
    assert len(d["Wkey"]) == dk and len(d["Wloc"]) == dl


def test_series_and_errors():
    r = client.get("/api/ecommerce/series?kw=0&loc=0&h=4").json()
    assert len(r["dates"]) == len(r["values"]) and r["rolling"]
    assert client.get("/api/nope/meta").status_code == 404
    assert client.get("/api/ecommerce/step/9999").status_code == 404


def test_page_and_scripts_are_not_cached_stale():
    for path in ("/", "/static/app.js", "/static/style.css"):
        assert client.get(path).headers.get("cache-control") == "no-cache"

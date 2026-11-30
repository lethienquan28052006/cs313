"""Contracts for the disease-interest Google Trends demo (data_sources/disease_trends.py)."""
import json

import numpy as np
import pytest
from fastapi.testclient import TestClient

from data_sources import disease_trends as dtr
from web.datasets import DATASETS, load_tensor
from web.server import app

client = TestClient(app)


def _write(tmp_path, geo, win, g, series):
    mids = dtr.GROUPS[g]
    (tmp_path / f"{geo}_{win}_g{g}.json").write_text(json.dumps({
        "geo": geo, "window": ["x", "y"], "mids": mids, "fetched_at": "2026-11-30T00:00:00+00:00",
        "series": {d: list(v) for d, v in series.items()}}))


def test_stitching_rescales_old_window_and_second_group(tmp_path, monkeypatch):
    monkeypatch.setattr(dtr, "RAW", tmp_path)
    old_dates = ["2021-06-06", "2021-11-28", "2021-12-05"]
    new_dates = ["2021-11-28", "2021-12-05", "2021-12-12"]
    # group 0: the old window is on a scale twice as large as the new one
    _write(tmp_path, "VN", "old", 0, {d: [20, 10, 2, 0, 4] for d in old_dates})
    _write(tmp_path, "VN", "new", 0, {d: [10, 5, 1, 0, 2] for d in new_dates})
    # group 1: Influenza (anchor) is 40 here against 10 in group 0 -> divide by 4
    _write(tmp_path, "VN", "old", 1, {d: [80, 8, 4, 0, 12] for d in old_dates})
    _write(tmp_path, "VN", "new", 1, {d: [40, 4, 2, 0, 6] for d in new_dates})

    out = dtr.stitch_country("VN")
    assert sorted(out) == ["2021-06-06", "2021-11-28", "2021-12-05", "2021-12-12"]
    flu, pertussis = "/m/0cycc", "/m/016ygs"
    # the old-only week lands on the new scale
    assert out["2021-06-06"][flu] == pytest.approx(10.0)
    # group 1 joins group 0 through the Influenza anchor
    assert out["2021-12-12"][pertussis] == pytest.approx(1.0)
    assert set(out["2021-12-12"]) == {t[0] for t in dtr.TOPICS}


def test_topics_and_groups_share_the_anchor():
    assert len(dtr.TOPICS) == 9 and len({t[0] for t in dtr.TOPICS}) == 9
    assert all(len(g) <= 5 and g[0] == dtr.ANCHOR for g in dtr.GROUPS)
    assert {m for g in dtr.GROUPS for m in g} == {t[0] for t in dtr.TOPICS}


def test_spec_matches_paper_setup():
    spec = DATASETS["disease"]
    assert (spec.freq, spec.lc, spec.lf, spec.period, spec.dt) == ("W", 104, 39, 52, 4)
    assert spec.map_view == "world" and spec.live is False
    assert len(spec.locations) == 48 and any(l[0] == "VN" for l in spec.locations)
    assert [k[0] for k in spec.keywords] == [t[1] for t in dtr.TOPICS]


@pytest.mark.skipif(not dtr.OUT.exists(), reason="disease_trends snapshot not built")
def test_snapshot_tensor_is_dense_and_weekly():
    tensor = load_tensor(DATASETS["disease"])
    T, K, L = tensor.raw.shape
    assert (K, L) == (9, 48) and T >= 400
    assert np.isfinite(tensor.raw).all() and tensor.raw.min() >= 0
    gaps = np.diff(np.array(tensor.dates, dtype="datetime64[D]")).astype(int)
    assert (gaps == 7).all()
    flu = tensor.raw[:, 0, :]
    assert (flu > 0).mean() > 0.9          # Influenza is searched every week almost everywhere


def test_eval_endpoint_shape():
    r = client.get("/api/disease/eval")
    assert r.status_code == 200
    ev = r.json()
    if not ev["available"]:
        pytest.skip("evaluation not computed")
    ids = {m["id"] for m in ev["methods"]}
    assert {"dtracker", "naive", "seasonal_naive", "no_diffusion", "no_seasonal"} <= ids
    for m in ev["methods"]:
        assert set(m["mae"]) == {str(h) for h in ev["horizons"]}
    assert client.get("/api/nope/eval").status_code == 404


def test_ui_has_eval_tab_and_dataset_deeplink():
    html = client.get("/").text
    assert 'data-view="eval"' in html and 'id="view-eval"' in html
    js = client.get("/static/app.js").text
    assert 'get("ds")' in js and "function drawEval" in js

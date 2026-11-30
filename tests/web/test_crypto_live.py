"""Offline scheduler and crypto live-job contracts; no real writer/network."""
import copy
import datetime as dt
import os

import pytest
from fastapi.testclient import TestClient

import web.server as server
from web.scheduler import next_boundary

UTC = dt.timezone.utc


def preserve_job(name):
    saved = copy.deepcopy(server._jobs[name])
    def restore():
        server._jobs[name] = saved
    return restore


def test_next_boundary_is_strict_and_utc():
    assert next_boundary(dt.datetime(2026, 11, 29, 12, 5, tzinfo=UTC)) == dt.datetime(2026, 11, 29, 12, 10, tzinfo=UTC)
    assert next_boundary(dt.datetime(2026, 11, 29, 12, 4, 59, tzinfo=UTC)) == dt.datetime(2026, 11, 29, 12, 5, tzinfo=UTC)
    plus_seven = dt.timezone(dt.timedelta(hours=7))
    local = dt.datetime(2026, 11, 29, 19, 6, tzinfo=plus_seven)
    assert next_boundary(local) == dt.datetime(2026, 11, 29, 12, 10, tzinfo=UTC)
    with pytest.raises(ValueError, match="timezone-aware"):
        next_boundary(dt.datetime(2026, 11, 29, 12, 0))


def test_scheduler_is_disabled_unless_explicitly_enabled(monkeypatch):
    events = []
    def fake_start(job):
        events.append("start")
        return lambda: events.append("stop")

    monkeypatch.setattr(server, "start_crypto_scheduler", fake_start)
    monkeypatch.delenv("CRYPTO_AUTO", raising=False)
    with TestClient(server.app):
        pass
    assert events == []

    monkeypatch.setenv("CRYPTO_AUTO", "1")
    with TestClient(server.app):
        assert events == ["start"]
    assert events == ["start", "stop"]


def test_crypto_success_updates_only_crypto_and_keeps_last_success(monkeypatch):
    restore = preserve_job("crypto")
    try:
        server._jobs["crypto"].update(running=False, log=[], error="old error", finished_at=None,
                                      last_success_at=None, snapshot=None)
        updates, builds = [], []
        monkeypatch.setattr(server.crypto, "update_unlocked", lambda log: updates.append(log) or (864, "2026-11-29T12:05"))
        def build_locked(name, progress=None, fetch=None):
            if fetch:
                fetch()
            builds.append(name)
            return {"dates": ["2026-11-29T12:05"]}
        monkeypatch.setattr(server.store, "build_locked", build_locked)
        monkeypatch.setattr(server.airquality, "update", lambda log=None: pytest.fail("must not fetch air quality"))

        server._refresh_job("crypto")
        job = server._jobs["crypto"]
        assert len(updates) == 1 and builds == ["crypto"]
        assert job["error"] is None and job["running"] is False
        assert job["snapshot"] == "2026-11-29T12:05"
        assert job["last_success_at"] and job["finished_at"]
    finally:
        restore()


def test_failed_crypto_fetch_preserves_last_successful_snapshot(monkeypatch):
    restore = preserve_job("crypto")
    try:
        server._jobs["crypto"].update(running=False, log=[], error=None, finished_at=None,
                                      last_success_at="2026-11-29T12:00:00+00:00", snapshot="2026-11-29T12:00")
        def offline(log):
            raise RuntimeError("exchange offline")
        monkeypatch.setattr(server.crypto, "update_unlocked", offline)
        def build_locked(name, progress=None, fetch=None):
            if fetch:
                fetch()
            pytest.fail("must not build after failed fetch")
        monkeypatch.setattr(server.store, "build_locked", build_locked)

        server._refresh_job("crypto")
        job = server._jobs["crypto"]
        assert "exchange offline" in job["error"]
        assert job["snapshot"] == "2026-11-29T12:00"
        assert job["last_success_at"] == "2026-11-29T12:00:00+00:00"
        assert job["running"] is False and job["finished_at"]
    finally:
        restore()


def test_load_that_finishes_after_invalidation_is_retried_not_cached(monkeypatch):
    import threading

    saved_cache = server._cache.get("crypto")
    server._cache.pop("crypto", None)
    original_load = server.store.load
    started = threading.Event()
    release = threading.Event()
    calls = []
    errors = []

    def blocked_load(name):
        bundle = original_load(name)
        calls.append(name)
        if len(calls) == 1:
            started.set()
            assert release.wait(5)
        return bundle

    def load_cached():
        try:
            server._get("crypto")
        except Exception as exc:  # deterministic evidence if retry itself fails
            errors.append(exc)

    monkeypatch.setattr(server.store, "load", blocked_load)
    thread = threading.Thread(target=load_cached, daemon=True)
    try:
        thread.start()
        assert started.wait(2)
        server._invalidate("crypto")
    finally:
        release.set()
        thread.join(timeout=5)
        if saved_cache is None:
            server._cache.pop("crypto", None)
        else:
            server._cache["crypto"] = saved_cache
    assert not thread.is_alive()
    assert not errors
    assert calls == ["crypto", "crypto"]


def test_airquality_refresh_never_targets_crypto(monkeypatch):
    restore = preserve_job("aq_hourly")
    try:
        builds = []
        monkeypatch.setattr(server.airquality, "update", lambda log=None: None)
        monkeypatch.setattr(server.crypto, "update", lambda log=None: pytest.fail("must not fetch crypto"))
        monkeypatch.setattr(server.store, "build", lambda name, progress=None: builds.append(name) or {"dates": ["old"]})
        server._refresh_job("aq_hourly")
        assert set(builds) == {"aq_hourly", "aq_daily"}
        assert "crypto" not in builds
    finally:
        restore()

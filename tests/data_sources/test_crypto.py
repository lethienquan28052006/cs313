"""Offline contracts for the five-minute public Binance crypto collector."""
import csv
import datetime as dt
import gzip

import pytest

from data_sources.crypto import ASSETS, INTERVAL_MS, prepare_snapshot, save_snapshot, validate_snapshot

UTC = dt.timezone.utc


def kline(open_ms, *, close="100.5", quote="2500.75", trades=19, close_ms=None):
    return [
        open_ms, "100", "101", "99", close, "12.5",
        open_ms + INTERVAL_MS - 1 if close_ms is None else close_ms,
        quote, trades, "2.5", "250.25", "0",
    ]


def complete_cells(timestamp, value=1.0):
    return {
        (timestamp, metric, asset): float(value)
        for asset, *_ in ASSETS
        for metric in ("close_price", "quote_volume", "trade_count")
    }


def one_bar_per_asset(bar_for_asset):
    def fetch(symbol, start_ms, end_ms):
        asset = symbol.removesuffix("USDT")
        return [bar_for_asset(asset, start_ms, end_ms)]
    return fetch


def test_kline_fields_and_interval_end_utc():
    now = dt.datetime(2026, 11, 29, 12, 5, 1, tzinfo=UTC)
    open_ms = int(dt.datetime(2026, 11, 29, 12, 0, tzinfo=UTC).timestamp() * 1000)

    def make(asset, start_ms, end_ms):
        return kline(open_ms, close="91000.25" if asset == "BTC" else "10",
                     quote="2500000.75" if asset == "BTC" else "20",
                     trades=4321 if asset == "BTC" else 21)

    cells = prepare_snapshot(one_bar_per_asset(make), now)
    assert cells[("2026-11-29T12:05", "close_price", "BTC")] == 91000.25
    assert cells[("2026-11-29T12:05", "quote_volume", "BTC")] == 2500000.75
    assert cells[("2026-11-29T12:05", "trade_count", "BTC")] == 4321


def test_unclosed_bar_is_excluded():
    now = dt.datetime(2026, 11, 29, 12, 5, 1, tzinfo=UTC)
    closed_open = int(dt.datetime(2026, 11, 29, 12, 0, tzinfo=UTC).timestamp() * 1000)
    active_open = closed_open + INTERVAL_MS

    def make(asset, start_ms, end_ms):
        if asset != "BTC":
            return kline(closed_open, close="10", quote="20", trades=21)
        return kline(active_open, close="999999", quote="888888", trades=777,
                     close_ms=active_open + INTERVAL_MS - 1)

    def fetch(symbol, start_ms, end_ms):
        asset = symbol.removesuffix("USDT")
        return [kline(closed_open), make(asset, start_ms, end_ms)]

    cells = prepare_snapshot(fetch, now)
    assert cells[("2026-11-29T12:05", "close_price", "BTC")] == 100.5
    assert not any(timestamp == "2026-11-29T12:10" for timestamp, _, _ in cells)
    assert 999999 not in cells.values() and 888888 not in cells.values()


def test_real_zero_bar_is_kept():
    now = dt.datetime(2026, 11, 29, 12, 5, 1, tzinfo=UTC)
    open_ms = int(dt.datetime(2026, 11, 29, 12, 0, tzinfo=UTC).timestamp() * 1000)
    cells = prepare_snapshot(one_bar_per_asset(
        lambda asset, start, end: kline(open_ms, quote="0", trades=0)), now)
    assert cells[("2026-11-29T12:05", "quote_volume", "BTC")] == 0.0
    assert cells[("2026-11-29T12:05", "trade_count", "BTC")] == 0.0
    assert ("2026-11-29T12:05", "trade_count", "BTC") in cells


def test_missing_asset_cell_is_rejected():
    now = dt.datetime(2026, 11, 29, 12, 5, 1, tzinfo=UTC)
    open_ms = int(dt.datetime(2026, 11, 29, 12, 0, tzinfo=UTC).timestamp() * 1000)

    def fetch(symbol, start_ms, end_ms):
        return [] if symbol == "AAVEUSDT" else [kline(open_ms)]

    with pytest.raises(ValueError, match=r"incomplete.*42/45"):
        prepare_snapshot(fetch, now)


def test_incremental_fetch_starts_after_last_snapshot():
    previous_open = dt.datetime(2026, 11, 29, 12, 0, tzinfo=UTC)
    now = previous_open + dt.timedelta(minutes=5, seconds=1)
    existing = complete_cells("2026-11-29T12:00", 3)

    calls = []
    def fetch(symbol, start_ms, end_ms):
        calls.append((symbol, start_ms, end_ms))
        return [kline(int(previous_open.timestamp() * 1000), close="9", quote="90", trades=9)]

    cells = prepare_snapshot(fetch, now, existing=existing)
    assert calls[0][0] == "BTCUSDT"
    assert {call[1] for call in calls} == {int(previous_open.timestamp() * 1000)}
    assert cells[("2026-11-29T12:00", "close_price", "BTC")] == 3
    assert cells[("2026-11-29T12:05", "close_price", "BTC")] == 9


def test_empty_snapshot_is_rejected(tmp_path):
    now = dt.datetime(2026, 11, 29, 12, 5, 1, tzinfo=UTC)
    with pytest.raises(ValueError, match="no completed snapshots"):
        prepare_snapshot(lambda symbol, start, end: [], now)
    path = tmp_path / "crypto.csv.gz"
    path.write_bytes(b"previous-valid-snapshot")
    with pytest.raises(ValueError, match="no completed snapshots"):
        save_snapshot({}, path)
    assert path.read_bytes() == b"previous-valid-snapshot"


def test_older_or_empty_incremental_response_cannot_claim_fresh_success():
    now = dt.datetime(2026, 11, 29, 12, 10, 1, tzinfo=UTC)
    existing = complete_cells("2026-11-29T12:00")
    with pytest.raises(ValueError, match=r"stale.*12:10"):
        prepare_snapshot(lambda symbol, start, end: [], now, existing=existing)

    older_open = int(dt.datetime(2026, 11, 29, 12, 0, tzinfo=UTC).timestamp() * 1000)
    with pytest.raises(ValueError, match=r"stale.*12:10"):
        prepare_snapshot(lambda symbol, start, end: [kline(older_open)], now, existing=existing)


def test_noop_is_valid_when_latest_completed_snapshot_already_exists():
    now = dt.datetime(2026, 11, 29, 12, 5, 1, tzinfo=UTC)
    existing = complete_cells("2026-11-29T12:05")
    result = prepare_snapshot(lambda symbol, start, end: [], now, existing=existing)
    assert result == existing


def test_negative_or_nonfinite_cells_are_rejected():
    cells = complete_cells("2026-11-29T12:00")
    cells[("2026-11-29T12:00", "close_price", "BTC")] = -1
    with pytest.raises(ValueError, match="finite non-negative"):
        validate_snapshot(cells)
    cells[("2026-11-29T12:00", "close_price", "BTC")] = float("nan")
    with pytest.raises(ValueError, match="finite non-negative"):
        validate_snapshot(cells)


def test_atomic_snapshot_round_trip_and_incomplete_write_protection(tmp_path):
    path = tmp_path / "crypto.csv.gz"
    cells = complete_cells("2026-11-29T12:00", 4)
    save_snapshot(cells, path)
    with gzip.open(path, "rt", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 45
    assert {(row["date"], row["query"], row["geo"]) for row in rows} == set(cells)

    before = path.read_bytes()
    broken = dict(cells)
    broken.pop(("2026-11-29T12:00", "close_price", "BTC"))
    with pytest.raises(ValueError, match=r"incomplete.*44/45"):
        save_snapshot(broken, path)
    assert path.read_bytes() == before

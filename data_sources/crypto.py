"""Five-minute Binance Spot snapshots for the observational crypto radar.

Public market-data endpoint only; no API key and no trading calls.  The output
uses the project's long CSV schema: ``date,query,geo,volume`` where query is a
metric and geo is a coin.  Timestamps name completed interval ends in UTC.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import gzip
import json
import math
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from .locks import dataset_lock, temporary_output

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "processed" / "crypto_5m.csv.gz"
INTERVAL_MS = 5 * 60 * 1000
INITIAL_BARS = 3 * 24 * 12
API_HOSTS = ("https://data-api.binance.vision", "https://api.binance.com")
METRICS = (
    ("close_price", "Giá cuối (USDT)"),
    ("quote_volume", "Volume (USDT)"),
    ("trade_count", "Số giao dịch"),
)
ASSETS = (
    ("BTC", "Bitcoin · BTC", "Core"),
    ("ETH", "Ethereum · ETH", "Core"),
    ("SOL", "Solana · SOL", "Layer-1"),
    ("BNB", "BNB · BNB", "Layer-1"),
    ("AVAX", "Avalanche · AVAX", "Layer-1"),
    ("SUI", "Sui · SUI", "Layer-1"),
    ("RENDER", "Render · RENDER", "AI"),
    ("FET", "Artificial Superintelligence Alliance · FET", "AI"),
    ("TAO", "Bittensor · TAO", "AI"),
    ("DOGE", "Dogecoin · DOGE", "Meme"),
    ("PEPE", "Pepe · PEPE", "Meme"),
    ("WIF", "dogwifhat · WIF", "Meme"),
    ("LINK", "Chainlink · LINK", "DeFi"),
    ("UNI", "Uniswap · UNI", "DeFi"),
    ("AAVE", "Aave · AAVE", "DeFi"),
)
METRIC_IDS = tuple(item[0] for item in METRICS)
ASSET_IDS = tuple(item[0] for item in ASSETS)
CellKey = tuple[str, str, str]


def _millis(value: dt.datetime) -> int:
    if value.tzinfo is None:
        raise ValueError("now must be timezone-aware UTC")
    return int(value.astimezone(dt.timezone.utc).timestamp() * 1000)


def _iso_interval_end(open_ms: int) -> str:
    instant = dt.datetime.fromtimestamp((open_ms + INTERVAL_MS) / 1000, dt.timezone.utc)
    return instant.strftime("%Y-%m-%dT%H:%M")


def validate_snapshot(cells: dict[CellKey, float]) -> list[str]:
    """Require every metric/asset at every timestamp on an exact five-minute grid."""
    stamps = sorted({key[0] for key in cells})
    if not stamps:
        raise ValueError("no completed snapshots")
    previous = None
    for stamp in stamps:
        present = {key for key in cells if key[0] == stamp}
        expected = {(stamp, metric, asset) for metric in METRIC_IDS for asset in ASSET_IDS}
        if present != expected:
            raise ValueError(f"{stamp} incomplete: {len(present & expected)}/{len(expected)} cells")
        current = dt.datetime.strptime(stamp, "%Y-%m-%dT%H:%M").replace(tzinfo=dt.timezone.utc)
        if previous is not None and current - previous != dt.timedelta(milliseconds=INTERVAL_MS):
            raise ValueError(f"{stamp} breaks the five-minute UTC grid")
        previous = current
        for key in expected:
            value = cells[key]
            if not math.isfinite(value) or value < 0:
                raise ValueError(f"{key} must be finite non-negative, got {value}")
    return stamps


def prepare_snapshot(fetch_symbol, now: dt.datetime, existing: dict[CellKey, float] | None = None) -> dict[CellKey, float]:
    """Fetch every asset and return a validated merged snapshot without writing files.

    ``fetch_symbol(symbol, start_ms, end_ms)`` is deliberately injected so unit
    tests can use Binance-shaped fixtures without network access.
    """
    cells = dict(existing or {})
    now_ms = _millis(now)
    latest_closed_open = now_ms // INTERVAL_MS * INTERVAL_MS - INTERVAL_MS
    if cells:
        last_stamp = max(key[0] for key in cells)
        last = dt.datetime.strptime(last_stamp, "%Y-%m-%dT%H:%M").replace(tzinfo=dt.timezone.utc)
        start_ms = _millis(last)
    else:
        start_ms = latest_closed_open - (INITIAL_BARS - 1) * INTERVAL_MS

    for asset in ASSET_IDS:
        rows = fetch_symbol(f"{asset}USDT", start_ms, now_ms)
        for row in rows:
            if int(row[6]) >= now_ms:
                continue  # current/incomplete kline; never let its moving values enter replay
            stamp = _iso_interval_end(int(row[0]))
            cells[(stamp, "close_price", asset)] = float(row[4])
            cells[(stamp, "quote_volume", asset)] = float(row[7])
            cells[(stamp, "trade_count", asset)] = float(row[8])
    stamps = validate_snapshot(cells)
    expected_latest = _iso_interval_end(latest_closed_open)
    if stamps[-1] != expected_latest:
        raise ValueError(f"stale data: expected latest completed interval {expected_latest}, got {stamps[-1]}")
    return cells


def _get_klines(symbol: str, start_ms: int, end_ms: int, limit: int = 1500) -> list:
    params = {"symbol": symbol, "interval": "5m", "startTime": start_ms, "endTime": end_ms, "limit": limit}
    last_error = None
    for attempt in range(4):
        host = API_HOSTS[attempt % len(API_HOSTS)]
        url = host + "/api/v3/klines?" + urllib.parse.urlencode(params)
        request = urllib.request.Request(url, headers={"User-Agent": "dtracker-crypto-demo/1.0"})
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                data = json.load(response)
            if not isinstance(data, list):
                raise RuntimeError(f"Binance returned a non-list response for {symbol}: {data!r}")
            return data
        except (urllib.error.URLError, TimeoutError, RuntimeError) as exc:
            last_error = exc
            if attempt < 3:
                time.sleep(min(2 ** attempt, 5))
    raise RuntimeError(f"cannot fetch {symbol}: {last_error}")


def _fetch_symbol(symbol: str, start_ms: int, end_ms: int) -> list:
    rows = []
    cursor = start_ms
    while cursor <= end_ms:
        batch = _get_klines(symbol, cursor, end_ms)
        if not batch:
            break
        rows.extend(batch)
        next_cursor = int(batch[-1][0]) + INTERVAL_MS
        if len(batch) < 1500 or next_cursor <= cursor:
            break
        cursor = next_cursor
    return rows


def load_snapshot(path: Path = OUT) -> dict[CellKey, float]:
    cells = {}
    if not path.exists():
        return cells
    with gzip.open(path, "rt", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            cells[(row["date"], row["query"], row["geo"])] = float(row["volume"])
    return cells


def save_snapshot(cells: dict[CellKey, float], path: Path = OUT) -> None:
    stamps = validate_snapshot(cells)
    with temporary_output(path) as temporary:
        with gzip.open(temporary, "wt", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(("date", "volume", "query", "geo"))
            for stamp in stamps:
                for metric in METRIC_IDS:
                    for asset in ASSET_IDS:
                        writer.writerow((stamp, repr(float(cells[(stamp, metric, asset)])), metric, asset))
        temporary.replace(path)


def update_unlocked(log=print) -> tuple[int, str]:
    existing = load_snapshot()
    log(f"[crypto] reading {len(existing)} existing cells")
    cells = prepare_snapshot(_fetch_symbol, dt.datetime.now(dt.timezone.utc), existing=existing)
    save_snapshot(cells)
    stamps = validate_snapshot(cells)
    added = len(cells) - len(existing)
    log(f"[crypto] {stamps[-1]} · {len(stamps)} snapshots · {added} new cells")
    return len(stamps), stamps[-1]


def update(log=print) -> tuple[int, str]:
    """Locked entry point for data-source-only CLI callers."""
    with dataset_lock("crypto"):
        return update_unlocked(log=log)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    update()

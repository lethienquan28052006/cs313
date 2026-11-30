"""Opt-in five-minute crypto scheduler with explicit shutdown and no self-overlap."""
from __future__ import annotations

import datetime as dt
import threading

UTC = dt.timezone.utc


def next_boundary(now: dt.datetime, minutes: int = 5) -> dt.datetime:
    if now.tzinfo is None:
        raise ValueError("now must be timezone-aware")
    if minutes <= 0:
        raise ValueError("minutes must be positive")
    now = now.astimezone(UTC)
    boundary = now.replace(minute=now.minute // minutes * minutes, second=0, microsecond=0)
    if boundary <= now:
        boundary += dt.timedelta(minutes=minutes)
    return boundary


def start_crypto_scheduler(job, minutes: int = 5):
    """Start one daemon loop and return an idempotent shutdown function."""
    stopping = threading.Event()

    def run():
        while not stopping.is_set():
            now = dt.datetime.now(UTC)
            due = next_boundary(now, minutes) + dt.timedelta(seconds=3)
            if stopping.wait(max(0.0, (due - now).total_seconds())):
                break
            job()

    thread = threading.Thread(target=run, name="crypto-5m-refresh", daemon=True)
    thread.start()

    def stop():
        stopping.set()
        thread.join(timeout=5)

    return stop

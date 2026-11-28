"""Daily air quality for the 34 Vietnamese provinces from the Open-Meteo Air Quality API.

Source: https://open-meteo.com/en/docs/air-quality-api (CAMS global model:
modelled values, not station measurements). No API key is required.

Output follows docs/interfaces.md: long CSV ``date,volume,query,geo`` where
``query`` is the pollutant and ``geo`` the province id, gzipped, plus a
``.meta.md`` describing the fetch.

    python -m data_sources.airquality            # fetch only the missing days
    python -m data_sources.airquality --full     # refetch everything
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
from collections import defaultdict
from pathlib import Path

from .provinces import PROVINCES

API = "https://air-quality-api.open-meteo.com/v1/air-quality"
POLLUTANTS = [  # api name, display name, unit
    ("pm2_5", "PM2.5", "μg/m³"),
    ("pm10", "PM10", "μg/m³"),
    ("nitrogen_dioxide", "NO₂", "μg/m³"),
    ("ozone", "O₃", "μg/m³"),
    ("carbon_monoxide", "CO", "μg/m³"),
    ("sulphur_dioxide", "SO₂", "μg/m³"),
]
FIRST_DAY = dt.date(2022, 8, 15)   # the API has no data for Vietnam before mid-August 2022
CHUNK_DAYS = 60
PACE_S = 12.0                      # 34 locations x 6 variables x 60 days ~ 90 API "calls"; limit is 600/min
MIN_HOURS = 18                     # a day needs at least this many hourly values
TZ = "Asia/Bangkok"                # GMT+7, Vietnam's offset
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "processed" / "airquality_vn.csv.gz"


def today_vn() -> dt.date:
    return (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=7)).date()


def _get(params: dict, retries: int = 4) -> list:
    url = API + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "dtracker-demo/1.0"})
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                data = json.loads(r.read())
            return data if isinstance(data, list) else [data]
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < retries - 1:
                time.sleep(65)
                continue
            raise RuntimeError(f"Open-Meteo HTTP {e.code}: {e.read()[:200]!r}") from e
        except (urllib.error.URLError, TimeoutError):
            if attempt == retries - 1:
                raise
            time.sleep(10)
    raise RuntimeError("unreachable")


def fetch_range(start: dt.date, end: dt.date, log=print) -> dict:
    """Return {(date, pollutant, geo): daily mean} for start..end inclusive."""
    out: dict = {}
    lats = ",".join(f"{p[2]:.3f}" for p in PROVINCES)
    lons = ",".join(f"{p[3]:.3f}" for p in PROVINCES)
    chunk_start = start
    first = True
    while chunk_start <= end:
        chunk_end = min(end, chunk_start + dt.timedelta(days=CHUNK_DAYS - 1))
        if not first:
            time.sleep(PACE_S)
        first = False
        log(f"  fetching {chunk_start} .. {chunk_end}")
        locs = _get({"latitude": lats, "longitude": lons, "hourly": ",".join(p[0] for p in POLLUTANTS),
                     "start_date": chunk_start.isoformat(), "end_date": chunk_end.isoformat(),
                     "timezone": TZ})
        for prov, loc in zip(PROVINCES, locs):
            hourly = loc["hourly"]
            for api_name, _, _ in POLLUTANTS:
                acc = defaultdict(list)
                for ts, v in zip(hourly["time"], hourly[api_name]):
                    if v is not None:
                        acc[ts[:10]].append(float(v))
                for day, vals in acc.items():
                    if len(vals) >= MIN_HOURS:
                        out[(day, api_name, prov[0])] = sum(vals) / len(vals)
        chunk_start = chunk_end + dt.timedelta(days=1)
    return out


def load(path: Path = OUT) -> dict:
    data = {}
    if path.exists():
        with gzip.open(path, "rt", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                data[(row["date"], row["query"], row["geo"])] = float(row["volume"])
    return data


def _complete_days(data: dict) -> list[str]:
    need = len(POLLUTANTS) * len(PROVINCES)
    count = defaultdict(int)
    for (day, _, _), v in data.items():
        if not math.isnan(v):
            count[day] += 1
    return sorted(d for d, c in count.items() if c == need)


def save(data: dict, path: Path = OUT, note: str = "") -> None:
    days = _complete_days(data)
    # keep a contiguous run of complete days only (the tensor needs a full grid)
    keep, prev = [], None
    for d in days:
        cur = dt.date.fromisoformat(d)
        if prev is not None and (cur - prev).days != 1:
            keep = []
        keep.append(d)
        prev = cur
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "volume", "query", "geo"])
        for d in keep:
            for api_name, _, _ in POLLUTANTS:
                for prov in PROVINCES:
                    w.writerow([d, f"{data[(d, api_name, prov[0])]:.2f}", api_name, prov[0]])
    meta = path.with_name(path.name + ".meta.md")
    meta.write_text(
        "# Dataset `airquality_vn`\n\n"
        f"- source: Open-Meteo Air Quality API ({API}), CAMS global model (modelled, not station data)\n"
        f"- variables: {', '.join(p[0] for p in POLLUTANTS)} (μg/m³), hourly -> daily mean (>= {MIN_HOURS} h), timezone {TZ}\n"
        f"- locations: {len(PROVINCES)} provincial units after the 2025 merger, administrative-centre coordinates (data_sources/provinces.py)\n"
        f"- date range: {keep[0] if keep else '-'} .. {keep[-1] if keep else '-'} ({len(keep)} days)\n"
        f"- fetched_at: {dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')}\n"
        + (f"- note: {note}\n" if note else ""),
        encoding="utf-8")


def update(full: bool = False, path: Path = OUT, log=print) -> int:
    """Fetch missing days up to yesterday (Vietnam time). Returns the number of new days."""
    data = {} if full else load(path)
    days = _complete_days(data)
    start = FIRST_DAY if not days else dt.date.fromisoformat(days[-1]) + dt.timedelta(days=1)
    end = today_vn() - dt.timedelta(days=1)
    if start > end:
        log("air quality data already up to date")
        return 0
    log(f"Open-Meteo: fetching {start} .. {end}")
    before = len(days)
    data.update(fetch_range(start, end, log))
    save(data, path)
    added = len(_complete_days(load(path))) - before
    log(f"added {added} day(s)")
    return added


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--full", action="store_true", help="refetch the whole history")
    update(full=ap.parse_args().full)

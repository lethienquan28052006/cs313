"""Air quality for the 63 Vietnamese provinces from the Open-Meteo Air Quality API.

Source: https://open-meteo.com/en/docs/air-quality-api (CAMS global model, about
0.4° grid: modelled values, not station measurements; neighbouring provinces can
share a grid cell). No API key is required.

One fetch of hourly values produces two datasets (docs/interfaces.md long CSV
``date,volume,query,geo``, ``query`` = pollutant, ``geo`` = ISO province code):

* ``airquality_vn_hourly.csv.gz``  hourly values, last ``HOURLY_DAYS`` days and onwards
* ``airquality_vn_daily.csv.gz``   daily means (>= MIN_HOURS hours) since mid-August 2022

    python -m data_sources.airquality            # fetch only what is missing
    python -m data_sources.airquality --full     # refetch everything
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import gzip
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from pathlib import Path

from .provinces import PROVINCES

API = "https://air-quality-api.open-meteo.com/v1/air-quality"
POLLUTANTS = [  # api name, display name
    ("pm2_5", "PM2.5"),
    ("pm10", "PM10"),
    ("nitrogen_dioxide", "NO₂"),
    ("ozone", "O₃"),
    ("carbon_monoxide", "CO"),
    ("sulphur_dioxide", "SO₂"),
]
UNIT = "μg/m³"
FIRST_DAY = dt.date(2022, 8, 15)   # no data for Vietnam before mid-August 2022
HOURLY_DAYS = 90                   # hourly history kept on a fresh fetch
CHUNK_DAYS = 30
PACE_S = 9.0                       # 63 locations x 6 variables x 30 days ~ 80 API "calls"; limit 600/min
MIN_HOURS = 18
TZ = "Asia/Bangkok"                # GMT+7
ROOT = Path(__file__).resolve().parents[1]
OUT_HOURLY = ROOT / "data" / "processed" / "airquality_vn_hourly.csv.gz"
OUT_DAILY = ROOT / "data" / "processed" / "airquality_vn_daily.csv.gz"


def now_vn() -> dt.datetime:
    return (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=7)).replace(tzinfo=None)


def _get(params: dict, retries: int = 4) -> list:
    url = API + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "dtracker-demo/1.0"})
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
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


def fetch_range(start: dt.date, end: dt.date, hourly_from: dt.datetime, log=print):
    """Return (daily, hourly) dicts keyed (timestamp, pollutant, geo) for start..end inclusive."""
    daily, hourly = {}, {}
    last_hour = now_vn().replace(minute=0, second=0, microsecond=0) - dt.timedelta(hours=1)
    today = now_vn().date()
    lats = ",".join(f"{p[2]:.3f}" for p in PROVINCES)
    lons = ",".join(f"{p[3]:.3f}" for p in PROVINCES)
    chunk_start, first = start, True
    while chunk_start <= end:
        chunk_end = min(end, chunk_start + dt.timedelta(days=CHUNK_DAYS - 1))
        if not first:
            time.sleep(PACE_S)
        first = False
        log(f"  fetching {chunk_start} .. {chunk_end}")
        locs = _get({"latitude": lats, "longitude": lons, "hourly": ",".join(p[0] for p in POLLUTANTS),
                     "start_date": chunk_start.isoformat(), "end_date": chunk_end.isoformat(), "timezone": TZ})
        for prov, loc in zip(PROVINCES, locs):
            h = loc["hourly"]
            for api_name, _ in POLLUTANTS:
                acc = defaultdict(list)
                for ts, v in zip(h["time"], h[api_name]):
                    if v is None:
                        continue
                    t = dt.datetime.fromisoformat(ts)
                    if t > last_hour:                 # later hours of today are forecasts
                        continue
                    acc[ts[:10]].append(float(v))
                    if t >= hourly_from:
                        hourly[(ts[:13] + ":00", api_name, prov[0])] = float(v)
                for day, vals in acc.items():
                    if day < today.isoformat() and len(vals) >= MIN_HOURS:
                        daily[(day, api_name, prov[0])] = sum(vals) / len(vals)
        chunk_start = chunk_end + dt.timedelta(days=1)
    return daily, hourly


def load(path: Path) -> dict:
    data = {}
    if path.exists():
        with gzip.open(path, "rt", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                data[(row["date"], row["query"], row["geo"])] = float(row["volume"])
    return data


def complete_stamps(data: dict, step: dt.timedelta) -> list[str]:
    """Timestamps with every (pollutant, province) present, last contiguous run only."""
    need = len(POLLUTANTS) * len(PROVINCES)
    count = defaultdict(int)
    for (ts, _, _) in data:
        count[ts] += 1
    stamps = sorted(ts for ts, c in count.items() if c == need)
    keep, prev = [], None
    for s in stamps:
        cur = dt.datetime.fromisoformat(s)
        if prev is not None and cur - prev != step:
            keep = []
        keep.append(s)
        prev = cur
    return keep


def save(data: dict, path: Path, step: dt.timedelta, what: str) -> int:
    stamps = complete_stamps(data, step)
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "volume", "query", "geo"])
        for s in stamps:
            for api_name, _ in POLLUTANTS:
                for prov in PROVINCES:
                    w.writerow([s, f"{data[(s, api_name, prov[0])]:.2f}", api_name, prov[0]])
    path.with_name(path.name + ".meta.md").write_text(
        f"# Dataset `{path.name.removesuffix('.csv.gz')}`\n\n"
        f"- source: Open-Meteo Air Quality API ({API}), CAMS global model (modelled, ~0.4° grid, not station data)\n"
        f"- variables: {', '.join(p[0] for p in POLLUTANTS)} ({UNIT}), {what}, timezone {TZ}\n"
        f"- locations: {len(PROVINCES)} provinces (pre-2025 units, ISO 3166-2:VN), capital coordinates (data_sources/provinces.py)\n"
        f"- range: {stamps[0] if stamps else '-'} .. {stamps[-1] if stamps else '-'} ({len(stamps)} steps)\n"
        f"- fetched_at: {dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')}\n",
        encoding="utf-8")
    return len(stamps)


def update(full: bool = False, log=print) -> dict:
    """Fetch what is missing in both files. Returns the number of new days / hours."""
    daily = {} if full else load(OUT_DAILY)
    hourly = {} if full else load(OUT_HOURLY)
    d_stamps = complete_stamps(daily, dt.timedelta(days=1))
    h_stamps = complete_stamps(hourly, dt.timedelta(hours=1))
    now = now_vn()
    d_start = FIRST_DAY if not d_stamps else dt.date.fromisoformat(d_stamps[-1]) + dt.timedelta(days=1)
    if h_stamps:
        hourly_from = dt.datetime.fromisoformat(h_stamps[-1]) + dt.timedelta(hours=1)
    else:
        hourly_from = dt.datetime.combine(now.date() - dt.timedelta(days=HOURLY_DAYS), dt.time())
    start = min(d_start, hourly_from.date())
    end = now.date()
    if hourly_from > now - dt.timedelta(hours=1) and d_start >= now.date():
        log("air quality data already up to date")
        return {"days": 0, "hours": 0}
    log(f"Open-Meteo: fetching {start} .. {end} (63 provinces, hourly)")
    new_d, new_h = fetch_range(start, end, hourly_from, log)
    daily.update(new_d)
    hourly.update(new_h)
    nd = save(daily, OUT_DAILY, dt.timedelta(days=1), f"hourly -> daily mean (>= {MIN_HOURS} h)")
    nh = save(hourly, OUT_HOURLY, dt.timedelta(hours=1), "hourly")
    out = {"days": nd - len(d_stamps), "hours": nh - len(h_stamps)}
    log(f"added {out['days']} day(s), {out['hours']} hour(s)")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--full", action="store_true", help="refetch the whole history")
    update(full=ap.parse_args().full)

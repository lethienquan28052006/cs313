"""Weekly Google Trends interest in infectious diseases for the 48 countries of the paper.

The tensor has the exact shape of the paper's Google Trends datasets:
keyword (disease topic) x location (country) x week.  Diseases are queried as
Google Trends *topics* (Knowledge Graph ids such as ``/m/0cycc`` = Influenza),
so "cúm", "influenza", "gripe" and "インフルエンザ" all count for the same
keyword and no language has to stand in for a country.

Google Trends returns weekly points only for windows of at most ~5 years and at
most 5 keywords per request, so each country is fetched as

* two windows, ``2017-06-04 .. 2022-06-04`` and ``2021-11-28 .. today``, which
  overlap by ~27 weeks; the older window is rescaled onto the newer one by the
  ratio of their sums over the overlap;
* two keyword groups of 5 that share ``Influenza`` as an anchor; the second
  group is rescaled so that its Influenza series matches the first group's.

Every raw response is cached in ``data/raw/disease_trends/`` (one JSON per
country, window and group), so an interrupted fetch resumes where it stopped
and a re-run only asks Google for what is missing.  ``--refresh-latest`` drops
the cached newest window to pick up the newest weeks.

    python -m data_sources.disease_trends            # fetch what is missing, rebuild the CSV
    python -m data_sources.disease_trends --refresh-latest
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import gzip
import json
import random
import time
from pathlib import Path

from data_sources.covid import COUNTRIES

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "disease_trends"
OUT = ROOT / "data" / "processed" / "disease_trends.csv.gz"

# (Google Trends topic id, keyword id used in the CSV, Vietnamese label)
TOPICS = [
    ("/m/0cycc", "influenza", "Cúm mùa"),
    ("/m/09wsg", "dengue", "Sốt xuất huyết"),
    ("/m/0g2gb", "measles", "Sởi"),
    ("/m/01k6yf", "mpox", "Mpox (đậu mùa khỉ)"),
    ("/m/01r6j", "chickenpox", "Thủy đậu"),
    ("/m/016ygs", "pertussis", "Ho gà"),
    ("/m/015z6_", "norovirus", "Norovirus"),
    ("/m/0175qf", "hfmd", "Tay chân miệng"),
    ("/m/02f84_", "rsv", "Virus hợp bào hô hấp (RSV)"),
]
ANCHOR = "/m/0cycc"
GROUPS = [
    [t[0] for t in TOPICS[:5]],
    [ANCHOR] + [t[0] for t in TOPICS[5:]],
]
KEYWORDS = tuple((t[1], t[2]) for t in TOPICS)
OLD_WINDOW = ("2017-06-04", "2022-06-04")
NEW_START = "2021-11-28"


def _windows(today: dt.date) -> list[tuple[str, str, str]]:
    return [("old", *OLD_WINDOW), ("new", NEW_START, today.isoformat())]


def _cache_file(geo: str, win: str, g: int) -> Path:
    return RAW / f"{geo}_{win}_g{g}.json"


def _fetch_one(client, geo: str, start: str, end: str, mids: list[str], log) -> dict:
    """{iso week date: [values in mids order]} for complete weeks only."""
    delay = 30
    for attempt in range(6):
        try:
            df = client.interest_over_time(mids, geo=geo, timeframe=f"{start} {end}")
            break
        except Exception as e:  # trendspy raises requests.HTTPError on 429
            if attempt == 5:
                raise
            log(f"    {geo}: {type(e).__name__} ({str(e)[:60]}...), chờ {delay}s")
            time.sleep(delay + random.uniform(0, 5))
            delay *= 2
    if "isPartial" in df.columns:
        df = df[~df["isPartial"].astype(bool)].drop(columns=["isPartial"])
    cols = list(df.columns)
    if len(cols) != len(mids):
        raise RuntimeError(f"{geo}: expected {len(mids)} columns, got {cols}")
    return {d.date().isoformat(): [float(v) for v in row] for d, row in zip(df.index, df.values)}


def fetch_raw(refresh_latest: bool = False, log=print, delay: float = 4.0) -> None:
    try:
        from trendspy import Trends  # optional dependency, only needed to download
    except ImportError as e:
        raise SystemExit("Cần trendspy để tải lại dữ liệu: .venv/bin/pip install -r requirements-dev.txt") from e

    RAW.mkdir(parents=True, exist_ok=True)
    client = Trends(request_delay=delay)
    wins = _windows(dt.date.today())
    todo = []
    for code, name, *_ in COUNTRIES:
        for win, start, end in wins:
            for g, mids in enumerate(GROUPS):
                p = _cache_file(code, win, g)
                if p.exists() and refresh_latest and win == "new":
                    p.unlink()
                if not p.exists():
                    todo.append((code, name, win, start, end, g, mids, p))
    log(f"Cần tải {len(todo)} truy vấn Google Trends (đã có cache cho phần còn lại)")
    for i, (code, name, win, start, end, g, mids, p) in enumerate(todo):
        log(f"  {i + 1}/{len(todo)} {code} {name} · cửa sổ {win} · nhóm {g}")
        series = _fetch_one(client, code, start, end, mids, log)
        p.write_text(json.dumps({"geo": code, "window": [start, end], "mids": mids,
                                 "fetched_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                                 "series": series}), encoding="utf-8")
        time.sleep(delay + random.uniform(0, 2))


def _load(geo: str, win: str, g: int) -> dict:
    return json.loads(_cache_file(geo, win, g).read_text(encoding="utf-8"))


def _ratio(num: float, den: float) -> float:
    return num / den if den > 0 else 1.0


def stitch_country(geo: str) -> dict[str, dict[str, float]]:
    """{date: {mid: value}} on one scale for one country (both windows, both groups)."""
    groups = []
    for g, mids in enumerate(GROUPS):
        old, new = _load(geo, "old", g)["series"], _load(geo, "new", g)["series"]
        overlap = sorted(set(old) & set(new))
        k = _ratio(sum(sum(new[d]) for d in overlap), sum(sum(old[d]) for d in overlap))
        merged = {d: [v * k for v in vals] for d, vals in old.items() if d < NEW_START}
        merged.update(new)
        groups.append({d: dict(zip(mids, vals)) for d, vals in merged.items()})
    base, extra = groups
    common = sorted(set(base) & set(extra))
    k = _ratio(sum(base[d][ANCHOR] for d in common), sum(extra[d][ANCHOR] for d in common))
    out = {}
    for d in common:
        row = dict(base[d])
        for mid, v in extra[d].items():
            if mid != ANCHOR:
                row[mid] = v * k
        out[d] = row
    return out


def build(log=print) -> int:
    mid2key = {mid: key for mid, key, _ in TOPICS}
    rows, dates = [], set()
    for code, *_ in COUNTRIES:
        series = stitch_country(code)
        peak = max((v for row in series.values() for v in row.values()), default=0.0) or 1.0
        for d, row in series.items():
            dates.add(d)
            for mid, v in row.items():
                rows.append((d, 100.0 * v / peak, mid2key[mid], code))
    rows.sort()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(OUT, "wt", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "volume", "query", "geo"])
        for d, v, k, g in rows:
            w.writerow([d, f"{v:.3f}", k, g])
    ds = sorted(dates)
    fetched = max(json.loads(p.read_text(encoding="utf-8"))["fetched_at"] for p in RAW.glob("*.json"))
    OUT.with_name(OUT.name + ".meta.md").write_text(
        "# Dataset `disease_trends`\n\n"
        "- source: Google Trends (web search), queried as Knowledge Graph *topics* so all languages count\n"
        "- keywords (topic id → key): "
        + ", ".join(f"`{mid}` → {key}" for mid, key, _ in TOPICS) + "\n"
        f"- locations: {len(COUNTRIES)} countries, the same set as the paper's datasets (data_sources/covid.py)\n"
        f"- range: {ds[0]} .. {ds[-1]} ({len(ds)} weeks, Sunday-start weeks as returned by Google)\n"
        f"- stitching: windows {OLD_WINDOW[0]}..{OLD_WINDOW[1]} and {NEW_START}..fetch date, rescaled on their "
        "overlap; keyword groups of 5 joined through the Influenza anchor; each country rescaled to max 100\n"
        "- caveat: Google Trends values are sampled and rounded to integers 0..100 per request, so a re-fetch "
        "gives slightly different numbers; small values are coarse\n"
        f"- fetched_at: {fetched}\n"
        "- rebuild: `python -m data_sources.disease_trends` (raw cache in data/raw/disease_trends/, not committed)\n",
        encoding="utf-8")
    log(f"wrote {OUT} ({len(ds)} weeks x {len(TOPICS)} diseases x {len(COUNTRIES)} countries)")
    return len(ds)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--refresh-latest", action="store_true", help="re-download the newest window")
    ap.add_argument("--build-only", action="store_true", help="only rebuild the CSV from the raw cache")
    ap.add_argument("--delay", type=float, default=4.0, help="seconds between Google requests")
    a = ap.parse_args()
    if not a.build_only:
        fetch_raw(refresh_latest=a.refresh_latest, delay=a.delay)
    build()


if __name__ == "__main__":
    main()

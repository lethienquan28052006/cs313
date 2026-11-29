"""COVID-19 daily new cases and deaths for the 48 countries of the D-Tracker paper.

Source: Google COVID-19 Open Data (https://github.com/GoogleCloudPlatform/covid-19-open-data),
licence CC BY 4.0, one file per country at
``https://storage.googleapis.com/covid19-open-data/v3/location/<CODE>.csv``.
The repository stopped updating in September 2022, so this is a replay dataset.

This rebuilds the same tensor as the authors' ``data/covid.csv.gz`` (991 days x
{new_confirmed, new_deceased} x 48 countries) from the original source instead of
copying their file (their repository has no licence). Negative daily values
(retroactive corrections) are clipped to 0; missing days are 0.

    python -m data_sources.covid
"""
from __future__ import annotations

import csv
import datetime as dt
import gzip
import io
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "processed" / "covid_world.csv.gz"
URL = "https://storage.googleapis.com/covid19-open-data/v3/location/{}.csv"
# the source stopped in mid-September 2022; from 14 Sep most countries report 0
# (62 % on the 14th, 100 % on the 16th), so the last incomplete days are dropped
START, END = dt.date(2020, 1, 1), dt.date(2022, 9, 13)
KEYS = [("new_confirmed", "Ca mắc mới"), ("new_deceased", "Ca tử vong mới")]

COUNTRIES = [
    # ISO alpha-2, Vietnamese name, lat, lon, continent
    ("AE", "UAE", 24.0, 54.0, "Châu Á"), ("AR", "Argentina", -34.0, -64.0, "Nam Mỹ"),
    ("AT", "Áo", 47.5, 14.5, "Châu Âu"), ("AU", "Úc", -25.0, 134.0, "Châu Đại Dương"),
    ("BD", "Bangladesh", 23.7, 90.4, "Châu Á"), ("BE", "Bỉ", 50.6, 4.6, "Châu Âu"),
    ("BR", "Brazil", -10.0, -52.0, "Nam Mỹ"), ("CA", "Canada", 56.0, -106.0, "Bắc Mỹ"),
    ("CH", "Thụy Sĩ", 46.8, 8.2, "Châu Âu"), ("CL", "Chile", -33.0, -71.0, "Nam Mỹ"),
    ("CN", "Trung Quốc", 35.0, 104.0, "Châu Á"), ("CO", "Colombia", 4.0, -73.0, "Nam Mỹ"),
    ("CZ", "Séc", 49.8, 15.5, "Châu Âu"), ("DE", "Đức", 51.2, 10.4, "Châu Âu"),
    ("DK", "Đan Mạch", 56.0, 10.0, "Châu Âu"), ("EG", "Ai Cập", 26.8, 30.8, "Châu Phi"),
    ("ES", "Tây Ban Nha", 40.4, -3.7, "Châu Âu"), ("FI", "Phần Lan", 64.0, 26.0, "Châu Âu"),
    ("FR", "Pháp", 46.6, 2.4, "Châu Âu"), ("GB", "Anh", 54.0, -2.0, "Châu Âu"),
    ("ID", "Indonesia", -2.5, 118.0, "Châu Á"), ("IE", "Ireland", 53.4, -8.0, "Châu Âu"),
    ("IL", "Israel", 31.0, 35.0, "Châu Á"), ("IN", "Ấn Độ", 22.0, 79.0, "Châu Á"),
    ("IQ", "Iraq", 33.0, 44.0, "Châu Á"), ("IR", "Iran", 32.0, 53.0, "Châu Á"),
    ("IT", "Ý", 42.8, 12.5, "Châu Âu"), ("JP", "Nhật Bản", 36.0, 138.0, "Châu Á"),
    ("KR", "Hàn Quốc", 36.5, 127.8, "Châu Á"), ("MX", "Mexico", 23.6, -102.5, "Bắc Mỹ"),
    ("MY", "Malaysia", 4.2, 102.0, "Châu Á"), ("NG", "Nigeria", 9.1, 8.7, "Châu Phi"),
    ("NL", "Hà Lan", 52.1, 5.3, "Châu Âu"), ("NO", "Na Uy", 61.0, 9.0, "Châu Âu"),
    ("PH", "Philippines", 12.9, 122.0, "Châu Á"), ("PK", "Pakistan", 30.4, 69.3, "Châu Á"),
    ("PL", "Ba Lan", 52.0, 19.1, "Châu Âu"), ("PT", "Bồ Đào Nha", 39.6, -8.0, "Châu Âu"),
    ("RO", "Romania", 45.9, 25.0, "Châu Âu"), ("RU", "Nga", 60.0, 90.0, "Châu Âu"),
    ("SA", "Ả Rập Xê Út", 24.0, 45.0, "Châu Á"), ("SE", "Thụy Điển", 62.0, 15.0, "Châu Âu"),
    ("TH", "Thái Lan", 15.9, 101.0, "Châu Á"), ("TR", "Thổ Nhĩ Kỳ", 39.0, 35.2, "Châu Á"),
    ("TW", "Đài Loan", 23.7, 121.0, "Châu Á"), ("US", "Hoa Kỳ", 39.8, -98.6, "Bắc Mỹ"),
    ("VN", "Việt Nam", 16.0, 107.8, "Châu Á"), ("ZA", "Nam Phi", -29.0, 24.0, "Châu Phi"),
]
assert len(COUNTRIES) == 48


def fetch(log=print) -> None:
    days = [(START + dt.timedelta(days=i)).isoformat() for i in range((END - START).days + 1)]
    rows = []
    for n, (code, name, *_rest) in enumerate(COUNTRIES):
        log(f"  {n + 1}/48 {code} {name}")
        req = urllib.request.Request(URL.format(code), headers={"User-Agent": "dtracker-demo/1.0"})
        with urllib.request.urlopen(req, timeout=120) as r:
            text = r.read().decode("utf-8")
        by_day = {row["date"]: row for row in csv.DictReader(io.StringIO(text))}
        for key, _ in KEYS:
            for d in days:
                v = by_day.get(d, {}).get(key) or "0"
                rows.append((d, max(0.0, float(v)), key, code))
        time.sleep(0.3)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(OUT, "wt", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "volume", "query", "geo"])
        for d, v, k, g in sorted(rows):
            w.writerow([d, f"{v:.0f}", k, g])
    OUT.with_name(OUT.name + ".meta.md").write_text(
        "# Dataset `covid_world`\n\n"
        "- source: Google COVID-19 Open Data, per-country files (CC BY 4.0); same source as the D-Tracker paper\n"
        f"- variables: {', '.join(k for k, _ in KEYS)} (daily counts, negative corrections clipped to 0)\n"
        f"- locations: {len(COUNTRIES)} countries, the same set as the authors' data/covid.csv.gz\n"
        f"- range: {days[0]} .. {days[-1]} ({len(days)} days); the source stopped updating in Sep 2022\n"
        f"- fetched_at: {dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')}\n",
        encoding="utf-8")
    log(f"wrote {OUT} ({len(days)} days)")


if __name__ == "__main__":
    fetch()

# Dataset `device` — original D-Tracker authors

- Upstream: https://github.com/Higashiguchi-Shingo/D-Tracker/blob/main/data/device.csv.gz
- Raw URL: https://raw.githubusercontent.com/Higashiguchi-Shingo/D-Tracker/main/data/device.csv.gz
- Verified upstream Git blob: 8cbaffe3407697df678f11092beb6702f8b050e9
- Schema: date,volume,query,geo; Google Trends volume in original merged source units.
- Demo filter: 2010-01-01..2022-12-31 inclusive -> 678 Sundays, 2010-01-03..2022-12-25, 8 keywords × 48 countries.
- Duplicate contract: upstream `df2ts` applies grouped SUM. In this interval there are 96 extra rows (all 2012-09-02); do not deduplicate or average them.
- Replay configuration: lc=104, lf=39, period=52, dt=4, global min-max normalization.
- Actual dataset contains 48 ISO country IDs (same set as current COVID catalog); paper prose may round this to 50.

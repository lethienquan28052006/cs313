# Dataset `chatapp` — original D-Tracker authors

- Upstream: https://github.com/Higashiguchi-Shingo/D-Tracker/blob/main/data/chatapp.csv.gz
- Raw URL: https://raw.githubusercontent.com/Higashiguchi-Shingo/D-Tracker/main/data/chatapp.csv.gz
- Verified upstream Git blob: a001284c0f8dfd8587753b2474b5d536c486595c
- Preserved compressed bytes: 3,624,251 bytes.
- Original range: 2006-01-01..2023-01-29; demo filters 2010-01-01..2022-12-31 to 678 weekly dates, eight social apps × 48 shared ISO countries.
- Filtered input contains exactly 260,352 unique `(date, query, geo)` keys and no duplicate keys. The same upstream grouped-SUM loader path remains enabled.
- Replay: lc=104, lf=39, period=52, dt=4, global min-max, raw Trends volume for UI.

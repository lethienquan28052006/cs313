# Dataset `disease_trends`

- source: Google Trends (web search), queried as Knowledge Graph *topics* so all languages count
- keywords (topic id → key): `/m/0cycc` → influenza, `/m/09wsg` → dengue, `/m/0g2gb` → measles, `/m/01k6yf` → mpox, `/m/01r6j` → chickenpox, `/m/016ygs` → pertussis, `/m/015z6_` → norovirus, `/m/0175qf` → hfmd, `/m/02f84_` → rsv
- locations: 48 countries, the same set as the paper's datasets (data_sources/covid.py)
- range: 2017-06-04 .. 2026-11-22 (495 weeks, Sunday-start weeks as returned by Google)
- stitching: windows 2017-06-04..2022-06-04 and 2021-11-28..fetch date, rescaled on their overlap; keyword groups of 5 joined through the Influenza anchor; each country rescaled to max 100
- caveat: Google Trends values are sampled and rounded to integers 0..100 per request, so a re-fetch gives slightly different numbers; small values are coarse
- fetched_at: 2026-11-30T10:44:11+00:00
- rebuild: `python -m data_sources.disease_trends` (raw cache in data/raw/disease_trends/, not committed)

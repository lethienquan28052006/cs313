# Dataset `airquality_vn_daily`

- source: Open-Meteo Air Quality API (https://air-quality-api.open-meteo.com/v1/air-quality), CAMS global model (modelled, ~0.4° grid, not station data)
- variables: pm2_5, pm10, nitrogen_dioxide, ozone, carbon_monoxide, sulphur_dioxide (μg/m³), hourly -> daily mean (>= 18 h), timezone Asia/Bangkok
- locations: 63 provinces (pre-2025 units, ISO 3166-2:VN), capital coordinates (data_sources/provinces.py)
- range: 2022-08-15 .. 2026-11-28 (1567 steps)
- fetched_at: 2026-11-29T15:26:17+00:00

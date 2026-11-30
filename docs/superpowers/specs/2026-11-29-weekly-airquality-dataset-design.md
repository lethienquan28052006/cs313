# Weekly air-quality dataset design

## Intent and scope

Add the friend's `demo/vn-air-quality` weekly Vietnam air-quality snapshot to the current Aurora demo as a fifth dataset, so the user can select it and explore all three existing views immediately.

## Goals

- Preserve the source snapshot: 224 weeks × 5 pollutants × 63 pre-2025 provinces, from 2022-08-08 through 2026-11-16.
- Display physical values in µg/m³ using `vn_air_raw.csv.gz`; reproduce the friend's per-pollutant min-max normalization inside the existing pipeline.
- Expose dataset id `vn_air`, label `Không khí · theo tuần`, as historical REPLAY with `lc=104`, `lf=13`, `period=52`, `dt=4`, `normalize=per_keyword`.
- Build only `data/processed/state/vn_air.state.json.gz`, then serve meta/series/step through the existing FastAPI/Aurora stack.
- Retain the source metadata and auxiliary FIRMS CSV without presenting fire counts as model inputs or causal evidence.

## Non-goals and anti-goals

- Do not merge the friend's `dtracker_lite`, standalone web UI/server, precomputed `results.json`, baselines or ablation pipeline.
- Do not modify the four current datasets, their CSV/state snapshots, model implementation, dependencies or Aurora design.
- Do not fetch CAMS/FIRMS, refresh other datasets, commit, push or create a worktree/branch; the user asked for immediate native implementation in the current workspace.

## Approaches considered

1. **Use the existing tensor/store/API/UI pipeline (selected).** Least duplication, one coherent demo, values remain in physical units and normalization is tested against the friend's normalized snapshot.
2. Import the friend's standalone `results.json` and write a second frontend adapter. It would preserve its exact old model outputs but duplicate schemas and presentation logic.
3. Merge the friend's full demo. It would create two models, two servers and two UIs without making the new dataset available inside Aurora.

## Implementation decisions

- Canonical model input: `vn_air_raw.csv.gz`; keep `vn_air.csv.gz` as the normalization reference and `vn_air.meta.md`/`vn_air_fires.csv` as provenance/context artifacts.
- Registry controls pollutant order; retain the friend's alphabetical pollutant order `CO, NO2, O3, PM10, PM2.5` and the shared 63-province catalog.
- `live=False` makes refresh mean replaying the stream and prevents the current Open-Meteo hourly/daily fetcher from being associated with this historical snapshot.
- Existing weekly UI fallback already supplies horizons 1/4/8/13 weeks. Add short source/label mappings only; no new UI layout.
- Ship one synchronized source snapshot plus generated `vn_air` state so the demo opens without a lengthy first run. `run.sh` includes only `vn_air` as an additional store target.

## Verification

- Registry/tensor contract and exact normalization comparison against `vn_air.csv.gz`.
- API meta/detail/series shape, units, horizons, REPLAY truthfulness and finite values.
- Full Python regression suite and diff check.
- Independent headless-browser subagent at desktop and mobile: select `vn_air`, inspect all three tabs, playback, controls, console/network and overflow. Never click refresh/run stream.

# Author Google Trends demos — design

## Intent and why

The user finds the custom weekly air-quality demo insufficiently close to the observed data and wants all Google Trends demos from the original D-Tracker authors, added one at a time. The goal is a faithful, inspectable reproduction inside the existing Aurora app—not merely more datasets or a claim that denser sampling guarantees better forecasts.

## Scope and sequence

Add five static REPLAY datasets in this order, each with its own tests, precomputed state and demo acceptance before the next begins:

| Order/id | Actual keywords | K | L | Upstream compressed size |
|---|---|---:|---:|---:|
| 1 `device` | Apple Watch, Fitbit, Galaxy, Google Pixel, MacBook, Xperia, iPad, iPhone | 8 | 48 | 3,820,290 B |
| 2 `pythonlib` | matplotlib, numpy, pandas, pytorch, scipy, sklearn, tensorflow | 7 | 48 | 2,470,313 B |
| 3 `programming` | CSS, HTML, Java, JavaScript, PHP, Ruby, SQL, python, swift | 9 | 48 | 4,942,830 B |
| 4 `chatapp` | facebook, instagram, slack, snapchat, tiktok, twitter, viber, whatsapp | 8 | 48 | 3,624,251 B |
| 5 `vod` | Apple TV, DAZN, HBO, Prime Video, hulu, netflix, youtube | 7 | 48 | 3,121,857 B |

COVID from the paper is already present, so it is not rebuilt. All five official Google Trends files use `date,volume,query,geo`. Filtering to 2010-01-01..2022-12-31 yields 678 weekly dates from 2010-01-03 through 2022-12-25; this measured value supersedes the paper's rounded table value of 676. The same 48 ISO country IDs used by the current COVID catalog are present in `device`; validate this set for every other file rather than assuming it.

## Fidelity decisions from upstream code and data

- Source: `https://raw.githubusercontent.com/Higashiguchi-Shingo/D-Tracker/main/data/<id>.csv.gz`; keep the exact original compressed file as `data/processed/<id>.csv.gz` and record its upstream Git blob ID in `<id>.meta.md`.
- `DatasetSpec`: `freq=W`, `lc=104`, `lf=39`, `period=52`, `dt=4`, `normalize=full`, `live=False`, `map_view=world`, `noun=mức quan tâm`; `rank_grid_dk=(2,3,4)`, `rank_grid_dl=(2,3,4)`, `rank_grid_ds=(0,1,2,3,4)`, `min_ranks=(2,2,0)`.
- Extend `DatasetSpec` with `date_from=2010-01-01`, `date_to=2022-12-31`, `sum_duplicates=True` for these five only. Current datasets retain empty date bounds and last-value behavior.
- Upstream `utils.df2ts` uses `groupby(...).sum()`: duplicate rows must be summed. Known examples include Device/Fitbit/US/2012-09-02 twice 180.5171899301617 and VoD/Apple TV/US/2012-09-02 twice 1212.4173950947577. Programming also contains small numeric differences across duplicate rows, so tests may not replace sums with averages.
- Add optional `horizons=(1,4,8,13,26,39)` and `default_h=13` to DatasetSpec/meta. Other datasets keep current fallback horizons/default behavior. This exposes all three paper evaluation horizons while defaulting to the readable 13-week case.
- Preserve raw Google Trends volume for API/UI; existing `normalize=full` reproduces upstream global min-max [0,1]. Do not upsample or synthesize denser observations.
- Keep the same raw source, filtered tensor, `lo/hi`, config and generated `<id>.state.json.gz` as one synchronized snapshot. Build exactly one dataset at a time; never run all stores, fetch Open-Meteo or rebuild existing COVID.

## Fit and forecast acceptance

The user-facing criterion is a visibly close in-window fit plus honest forecast behavior. Each dataset records offline acceptance evidence only; the existing API and full-`lf` UI MAE card remain unchanged.

1. In-window observed/fitted charts and finite normalized fitting MAE at the latest step, `mean(abs((trend+seasonal+outlier)[:104] - X[t-104:t]))` over **all 104×K×48 cells**.
2. Pointwise out-of-sample h=13 MAE on the normalized scale over identical eligible steps/all cells: truth `X[t+12]` for every `t+12<T`; D-Tracker `s.forecast[12]`; persistence `X[t-1]`; seasonal naive `X[t+12-52]` (already available because every stream step starts at t≥108). Average errors across the same known steps, not a mixture of different horizons.
3. A screenshot of the selected dataset's Overview and a desktop/mobile interaction smoke.
4. No threshold invented after the fact and no promise that the current reimplementation reproduces upstream numbers exactly. Technical correctness is the sequential gate, not an adjustable accuracy target: a weak fit is documented but does not block the other requested author datasets. Expose limitations rather than hiding baselines or selecting an artificial horizon.

Dense real observations may help when they provide informative periodic/spatial structure, but repeated/interpolated points add no information. Separate fitting error from future forecast MAE in documentation and presentation.

## UI/bootstrap decisions

- Short labels: `Thiết bị`, `Thư viện Python`, `Lập trình`, `Mạng xã hội`, `Video/Giải trí`; short source: `D-Tracker · Google Trends`.
- Reuse `covid.COUNTRIES` for world coordinates after asserting exact 48-ID set equality; do not geocode or add a new UI/map framework.
- Add each dataset to `run.sh` only when its data/state task is complete. The loop grows sequentially to `... device pythonlib programming chatapp vod`.
- Existing dataset scrollers remain responsible for ten total dataset buttons; no new layout is planned without browser evidence.
- Restart only the fresh uvicorn process on port 8766 as needed after registry changes. Leave previously running unrelated servers alone.

## Non-goals/constraints

- No official model code import, no deep-learning baseline, no new dependency, no artificial interpolation and no claim of causal diffusion.
- No changes to existing dataset values/state or model algorithm, no rewrite of Aurora, no real refresh/run-stream during browser checks.
- No new worktree/branch, commit or push; work directly in the current dirty workspace as already chosen by the user.
- Do not import upstream baselines/ablation pipelines. Preserve existing API contracts additively.

## Completion

A dataset is complete only when its source identity and duplicate/date behavior pass, raw/shape/config pass, API starts from its own state with finite values and expected dimensions, focused + full suites pass, and a fresh browser subagent verifies it without POST/rebuild. A final independent review covers shared loader/UI changes plus all five specs and evidence. Known minor test-contract gaps from the preceding `vn_air` review remain separately deferred; do not mix unrelated hardening into this project.

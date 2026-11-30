# Crypto Narrative Radar Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a five-minute, 15-coin observational dashboard showing fixed narratives, learned `Wloc` groups, price/activity trends and truthful model diffusion without trading recommendations.

**Architecture:** A standard-library Binance collector writes the existing long-CSV tensor representation. Existing D-Tracker precompute/API/walk-forward remains authoritative, with a causal live scale and network-specific interpretation/rendering. A guarded FastAPI scheduler updates every five minutes while the browser either follows the latest snapshot or preserves a historical inspection.

**Tech Stack:** Python 3.10+, NumPy, FastAPI, vanilla JavaScript, bundled Plotly; no new dependency.

**Spec:** `docs/superpowers/specs/2026-11-29-crypto-narrative-radar-design.md`

## Global Constraints

- Tensor catalogues are exactly 15 assets × `close_price,quote_volume,trade_count`; completed five-minute bars only, with interval-end UTC timestamps.
- Missing values are errors, not zero. No unfinished candle, fake geographic coordinate, funding/search metric, 1-second model update or buy/sell/hold recommendation.
- Initial source has 864 five-minute timestamps; model `lc=576,lf=12,period=288,dt=1,time_scale=12`, horizons `1,3,6,12`, default `6`.
- Existing datasets/models/state/source bytes stay unchanged. No framework/dependency installation, git mutation or external account/service.
- Only one data/model writer may run across the active build. Do not launch `web.store crypto` until the existing Chatapp build has completed; never run `run.sh` or refresh during acceptance.
- Work directly in the native uncommitted tree. No commit steps: each task instead ends with its named green test command and ledger evidence.
- Every browser acceptance is a fresh subagent after implementation, automatic scheduling disabled, GET-only and at most three screenshots per round. Repeat after any UI fix.

## Review Focus

- Binance returns a real zero-volume bar or omits a bar: retain explicit zero but reject missing cells; covered by Task 1 fixture tests.
- A post-calibration price exceeds its old maximum: preserve values >1 rather than clipping/rescaling history; covered by Task 2 scale tests.
- Network arrows are nonzero `D` but zero instantaneous flux: do not draw them; covered by Task 3 interpretation tests.
- A scheduled fetch fails while a viewer studies an old step: retain last good data and do not reset the viewer; covered by Task 4 API tests and Task 5 browser checks.
- Auto-follow races a pending `series`/`step` response or a user reveal: preserve request identity and inspection state; covered by Task 5 delayed-response browser checks.

---

### Task 1: Public Binance snapshot collector

**Files:**
- Create: `data_sources/crypto.py`
- Create: `tests/data_sources/test_crypto.py`
- Create at runtime: `data/processed/crypto_5m.meta.md`

**Interfaces:**
- Produces `prepare_snapshot(fetch_symbol, now, existing=None) -> dict[(timestamp,metric,asset),float]`; `save_snapshot(cells,path)` validates complete five-minute cells and atomically writes long CSV.
- `fetch_symbol(symbol,start_ms,end_ms) -> list[BinanceKlineArray]` is injected in tests. Production `update(log=print)` supplies the public paginated collector.

- [ ] Write fixture tests `test_kline_fields_and_interval_end_utc`, `test_unclosed_bar_is_excluded`, `test_real_zero_bar_is_kept`, `test_missing_asset_cell_is_rejected` and `test_incremental_fetch_starts_after_last_snapshot`. Use kline indices 4/7/8 for close/quote volume/trades; assert exact values and that the active bar's changing values never appear.
- [ ] Run `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -p no:cacheprovider tests/data_sources/test_crypto.py -q` and watch the five behavior tests fail because the module/functions are absent.
- [ ] Implement catalogues and pure parsing/preparation in `data_sources/crypto.py`. Use open time + five minutes as timestamp, `close_time < now` for completed data, dictionary de-duplication and complete `45 cells/timestamp` validation. Implement paginated public HTTP with retries and the two configured public hosts, but no import-time network/file side effects.
- [ ] Implement `save_snapshot`: validate the atomic five-minute grid, gzip to a sibling temporary file and replace only after successful serialization. Keep the previous snapshot on preparation/fetch failure.
- [ ] Re-run the focused tests, then the full suite `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -p no:cacheprovider -q`; expect the new tests PASS and no existing regression.
- [ ] Add static source metadata describing endpoint/fields/catalogue/UTC/missing-data rules. Do not fetch/save production data yet and record Task 1 evidence in `.superpowers/sdd/2026-11-29-crypto-narrative-radar/progress.md`.

### Task 2: Crypto tensor, causal scale and initial precompute

**Files:**
- Modify: `web/datasets.py`
- Modify: `web/server.py` only for five-minute horizon metadata needs discovered by tests
- Modify: `web/interpret.py:22-28` for five-minute future dates
- Create: `tests/web/test_crypto.py`
- Create at runtime: `data/processed/crypto_5m.csv.gz`, `data/processed/state/crypto.state.json.gz`

**Interfaces:**
- Adds `DATASETS["crypto"]` with `freq="5m"`, `map_view="network"`, `normalize="max_each"`, exact spec configuration and nullable lat/lon.
- `norm_constants(spec,raw)` returns stored zero/minmax arrays for existing specs; for `max_each`, zero `lo` and per-cell max `hi` over `raw[:spec.lc]`. `store.build` stores/resumes these constants unchanged.
- `future_dates(last,n,"5m")` advances exactly five minutes.

- [ ] Write failing config/tensor tests for `(T,3,15)`, exact asset/metric order, no geographic coordinates, and API horizon `h=6` = 30 minutes. Write a synthetic causal scale test whose future value exceeds the initial max; assert `X>1`, all values non-negative and no effect from the future value on saved constants.
- [ ] Run the focused tests and verify RED from missing `crypto`/`max_each`/five-minute support. Do not weaken tests after importing real data.
- [ ] Add the additive dataset/config normalization and five-minute handling with no change to other specs. Fetch exactly the real 15-symbol initial snapshot with one `python -m data_sources.crypto` invocation; verify 864 timestamps and `864×3×15=38,880` long rows, all complete and finite, and source metadata/provenance.
- [ ] Capture protected hashes before the build. After confirming no Chatapp/other writer remains, run exactly `.venv/bin/python -m web.store crypto` with a single bounded background log; never `--rebuild` if a valid checkpoint can resume.
- [ ] Verify strict gzip, record the source SHA-256, confirm 288 initial steps, finite forecasts/source-date/config match, append/resume adds only new work and protected hashes are unchanged. Run focused tests plus the full suite; rerun after any repair.
- [ ] Record initial fit and h=6/persistence errors on identical known pairs in the workspace. Do not claim a forecast win. Add the crypto registry/UI short labels only after `ready=true` if needed; defer run.sh advertisement until Task 5.

### Task 3: Network groups, trends and truthful diffusion

**Files:**
- Create: `web/network.py`
- Modify: `web/interpret.py`, `web/server.py`
- Modify: `web/static/app.js`, `web/static/index.html`, `web/static/style.css`
- Create: `tests/web/test_crypto_network.py`
- Modify: `tests/web/test_static_ui.py`

**Interfaces:**
- `network_layout(spec,loc_groups) -> {"nodes":[{"x":float,"y":float}],"hubs":[...],"narratives":[...]}` supplies deterministic, non-geographic coordinates to `detail["network"]` only for crypto.
- Existing `detail.arrows` remains the sole flow contract and source/destination semantics are unchanged.
- `freq="5m"` formatters name steps/minutes consistently; network copy uses coin/group language.

- [ ] Write failing Python tests for deterministic 15-node/finite-hub layout, nullable geo, `F` gating (a positive `D` with a non-positive gap has no emitted arrow), five-minute offsets and `network` detail shape. Add static landmark tests only for new disclosure/control IDs that JS actually consumes.
- [ ] Run focused/static tests and verify RED. Implement `web/network.py` and additive `map_view="network"` branches while preserving geographic render paths for every existing dataset.
- [ ] Render fixed-narrative columns plus `Wloc` colours/nodes, node/detail synchronization, raw USDT close-price trends and an explicitly labelled optional rebase-to-100 comparison. Render diffusion hubs from flux arrows; show the exact “không phải dòng tiền thật” explanation and no arrow when none is active.
- [ ] Keep existing walk-forward fit/forecast/actual masking and full/partial/zero-known comparisons. Network changes must not leak future actuals or treat forecast as advice. Replace visible country/region wording only in the crypto path.
- [ ] Run focused tests and the complete suite. Review diff-check and all protected hashes; do not declare visual acceptance until Task 5's independent browser round.

### Task 4: Guarded scheduler, stale status and non-disruptive follow-latest

**Files:**
- Create: `web/scheduler.py`
- Modify: `web/server.py`, `data_sources/crypto.py`
- Modify: `web/static/app.js`, `web/static/index.html`, `web/static/style.css`
- Create: `tests/web/test_crypto_live.py`

**Interfaces:**
- `next_boundary(now,minutes=5) -> datetime` returns the next strict boundary; scheduler waits until boundary + three seconds and invokes the same `_refresh_job("crypto")` through a stop event.
- Successful jobs expose `last_success_at` and `snapshot`; failures preserve these and expose `error`/`finished_at`. `CRYPTO_AUTO=1` is the only scheduler opt-in.
- Crypto-only refresh calls `crypto.update()` + `store.build("crypto")`; air-quality refresh never targets crypto and crypto refresh never updates air quality.

- [ ] Write failing tests for strict boundary/UTC alignment, opt-in startup/shutdown, crypto-only successful routing, last-success/snapshot metadata, failed-fetch stale preservation and air-quality target separation. Stub network/build at the external boundary; invoke jobs synchronously in tests.
- [ ] Run focused tests and watch RED. Implement the scheduler/lifespan and exact job routing with the single-running-job guard. Do not start a scheduler during unit/API tests.
- [ ] Add frontend `STALE` and last-successful-five-minute timestamp copy. Poll status lightly; a new completed snapshot may auto-load only at latest step/phase 0/not playing. Earlier-step, phase 1/2 or playing viewers retain identity and receive a “có snapshot mới” action. That action loads the completed snapshot rather than POSTing another refresh.
- [ ] Preserve delayed-response invalidation and controls while fresh metadata loads. Test focused Python/static contracts and the full suite. No live writer during browser acceptance.

### Task 5: Full verification, documentation and independent acceptance

**Files:**
- Modify: `run.sh`, `README.md`, `web/README.md`, `docs/interfaces.md`
- Evidence: `.superpowers/sdd/2026-11-29-crypto-narrative-radar/`
- Browser evidence: approved temp `crypto-narrative-report.json` plus at most two screenshots

- [ ] Re-read every spec section and map it to implementation/test evidence; add any missing failing test before changing production code. Run the complete suite and `git diff --check`; run strict gzip/data-shape/source/state/protected-hash checks and fit/h=6 metrics again.
- [ ] Document collector/update/offline behavior and tensor axes in root/web docs. Add crypto to `run.sh` only after state is ready. Default normal `run.sh` to `CRYPTO_AUTO=1`; `SKIP_FETCH=1` defaults automatic fetching off unless explicitly overridden. Preserve all existing dataset startup behavior.
- [ ] Restart only this session's managed server with `CRYPTO_AUTO=0`; verify `/api/datasets` contains the old ready datasets and crypto `ready=true/live=true`. Delegate a fresh-context headless acceptance with automatic scheduler off and no POST/refresh/rebuild/fresh production writes.
- [ ] Browser acceptance must cover fixed vs learned groups, all 15 nodes, three metrics, h=1/3/6/12, network/detail sync, raw/rebased trends, flux/no-flux truth, three-phase reveal and independent MAE pairs, pending stale-response clearing, phase/history non-interruption using controlled GET responses, three tabs, mobile overflow, playback and zero console/network errors. Save at most `crypto-desktop-overview.png` and `crypto-mobile-overview.png`; no unsupported aesthetic claims.
- [ ] Review any subagent edit, repeat focused/full suites and a fresh browser round after every fix. Dispatch one fresh final scoped code review of crypto and shared-file changes; fix Critical/Important findings RED→GREEN and log deferred minors/rulings. Leave only the intended server, then optionally start `CRYPTO_AUTO=1` for the user's demo after acceptance is complete.

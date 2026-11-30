# Weekly Air-quality Dataset Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add the friend's weekly Vietnam air-quality dataset as a working fifth dataset in the existing Aurora demo.

**Architecture:** Preserve the friend's CSV snapshot, load the raw µg/m³ tensor through `web.datasets`, and reuse `web.store`, FastAPI and the current vanilla JS/Plotly UI. No second model, server or frontend is introduced.

**Tech Stack:** Python 3.11, NumPy, FastAPI, pytest, vanilla JavaScript, headless Chrome.

**Spec:** `docs/superpowers/specs/2026-11-29-weekly-airquality-dataset-design.md`

## Global Constraints

- Dataset id `vn_air`; 224 dates, five pollutants, 63 provinces; 2022-08-08 through 2026-11-16.
- `lc=104`, `lf=13`, `period=52`, `dt=4`, `freq=W`, `normalize=per_keyword`, `live=False`.
- Do not alter existing datasets/state/model behavior; never target their refresh/build commands.
- No new dependencies, branch/worktree, commit or push.
- Run every browser verification after implementation in a subagent; do not click refresh/run stream.

## Review Focus

1. Raw/scaled files confused: compare pipeline normalization against the friend's `vn_air.csv.gz` in Task 1.
2. Pollutant/province order changes values: assert IDs, order, shape and endpoint dimensions in Tasks 1–2.
3. Historical data labeled live: assert `live=False` in registry/API and REPLAY copy in Task 3.
4. State/data mismatch or stale server cache: generate only `vn_air` state and use a fresh uvicorn process for Task 3.
5. Weekly UI hidden assumptions: browser-check horizons, all tabs, playback, map/detail/MAE and mobile overflow in Task 3.

---

### Task 1: Preserve and validate the dataset contract

**Files:**
- Create: `data/processed/vn_air_raw.csv.gz`, `data/processed/vn_air.csv.gz`, `data/processed/vn_air.meta.md`, `data/processed/vn_air_fires.csv`
- Modify: `web/datasets.py`
- Create: `tests/web/test_weekly_airquality.py`

**Interfaces:**
- Consumes: `origin/demo/vn-air-quality` snapshot and `DatasetSpec`.
- Produces: `DATASETS["vn_air"]`, tensor `(224,5,63)` and raw-to-normalized equivalence used by store/API.

- [ ] Write failing tests asserting registry config, exact dates/shape/keyword order and a raw CO sample; compare `normalize(raw, *norm_constants(...))` with the friend's normalized CSV within rounding tolerance.
- [ ] Run `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -p no:cacheprovider tests/web/test_weekly_airquality.py -q`; verify RED because `vn_air` is absent.
- [ ] Extract only the four named snapshot files from the existing remote-tracking ref and register `vn_air` without a fetcher or new dependency.
- [ ] Rerun the focused tests and existing web tests; verify PASS without generating state yet.

### Task 2: Build the fifth demo state and wire bootstrap/labels/docs

**Files:**
- Create: `data/processed/state/vn_air.state.json.gz`
- Modify: `web/static/app.js`, `run.sh`, `README.md`, `web/README.md`
- Modify: `tests/web/test_weekly_airquality.py`

**Interfaces:**
- Consumes: `DATASETS["vn_air"]`, raw CSV and current stream/store.
- Produces: loadable `vn_air` state, weekly short labels and immediate selection through `/api/datasets`.

- [ ] Add failing API tests for dataset discovery, meta truthfulness/config, detail dimensions/`lc+lf`, 13-week series/horizon behavior and finite physical values; run to see RED/503 before state generation.
- [ ] Add `vn_air` to the `run.sh` store loop and add only its short label/source mappings; document that the snapshot is weekly historical REPLAY and uses five pollutants without SO₂.
- [ ] Run exactly `.venv/bin/python -m web.store vn_air` (never `run.sh`); retain its log and verify no other data/state path changed.
- [ ] Run focused and full suites; verify API contracts PASS and old tests stay GREEN.

### Task 3: Independent demo acceptance

**Files:**
- Modify only if acceptance exposes a defect: files from Tasks 1–2.

**Interfaces:**
- Consumes: completed `vn_air` state and a fresh uvicorn process on an unused local port.
- Produces: verified fifth Aurora dataset and concise acceptance evidence.

- [ ] Start only uvicorn on an unused port; do not fetch or rebuild anything.
- [ ] Dispatch a browser subagent to select `vn_air`; verify REPLAY, 224 dates, five keywords, 63 locations, raw-unit map/stats, all three tabs, horizons 1/4/8/13, point/location/keyword changes, play/pause, finite MAE, console/network and desktop/mobile overflow.
- [ ] Review the report/diff, run focused and full suites plus `git diff --check`, and record that existing data/state files were untouched.
- [ ] Leave the fresh demo server running and report its URL, tests and any real limitation. No commit/push.

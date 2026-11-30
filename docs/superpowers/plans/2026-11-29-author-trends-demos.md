# Author Google Trends Demos Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add Device, Pythonlib, Programming, Chatapp and VoD from the original D-Tracker authors as five sequential, working REPLAY datasets in the current Aurora demo.

**Architecture:** Preserve each upstream CSV and extend the existing tensor loader with opt-in date filtering and duplicate summation. Reuse current world coordinates, normalization, stream/state, FastAPI and JS/Plotly; add only dataset specs/labels and optional horizon config. Build and accept one dataset before starting the next.

**Tech Stack:** Python 3.11, NumPy, FastAPI, pytest, vanilla JavaScript, headless Chrome.

**Spec:** `docs/superpowers/specs/2026-11-29-author-trends-demos-design.md`

## Global Constraints

- Sequence: `device → pythonlib → programming → chatapp → vod`; never rebuild COVID or existing AQ/ecommerce/vn_air states.
- Exact data bounds: 2010-01-01..2022-12-31, 678 dates; sum duplicates; global min-max; `lc=104`, `lf=39`, `period=52`, `dt=4`.
- No sampling/interpolation, model-code import, new dependency, commit/push or real browser refresh/rebuild.
- Source files retain upstream blob identity; generated states use the matching filtered tensor/config.
- Every browser round belongs to a fresh subagent after implementation and may fix scoped UI defects without touching data/state.

## Review Focus

1. Duplicate upstream rows changed/dropped: fixture and real duplicate-sum assertions in Tasks 1–2, plus every spec's normalized source audit in Tasks 2–6.
2. Wrong country/order mapping: independent 48-ID set and keyword-order checks in each dataset task.
3. Paper period/horizon lost: test optional horizons/default_h and date offsets in each dataset's API acceptance.
4. Dataset state confused with another snapshot: focused discovery/meta/state/config checks and one fresh server cache per completed dataset.
5. In-window fit presented as future skill: each dataset records normalized all-cell fitting MAE and pointwise normalized h=13 forecast/persistence/52-week errors offline, without changing the existing full-lf API/UI MAE card.

---

### Task 1: Opt-in upstream contract support and Device

**Files:**
- Modify: `web/datasets.py`, `web/server.py`, `web/static/app.js`, `run.sh`, `README.md`, `web/README.md`
- Create: `data/processed/device.csv.gz`, `data/processed/device.meta.md`, `data/processed/state/device.state.json.gz`, `tests/web/test_author_trends.py`

**Interfaces:**
- Consumes: upstream Device CSV and shared DatasetSpec/load/store/API.
- Produces: optional `date_from/date_to/sum_duplicates/horizons/default_h`, fully working Device as the pattern for Tasks 2–5.

- [ ] Write failing tests for Device config, exact 8 keyword IDs/48-ID set, 678×8×48 filtered tensor and the independent Fitbit duplicate sum `361.0343798603234`; test API horizon config/meta and fitting/baseline metrics once state exists.
- [ ] Verify RED because Device and optional fields are absent; do not create state yet.
- [ ] Add backward-compatible optional DatasetSpec fields and meta/JS horizon handling; implement filtered duplicate summation only when `sum_duplicates=True`. Preserve current defaults and add Device's spec/source/UI/bootstrap/docs.
- [ ] Download only Device from the official raw URL, verify blob `8cbaffe3407697df678f11092beb6702f8b050e9`, then run exactly `.venv/bin/python -m web.store device`; save build log and verify other data hashes.
- [ ] Rerun focused/web/full tests. Record offline latest normalized fit MAE over all 104×8×48 cells and pointwise h=13 MAE for `forecast[12]`, `X[t-1]` persistence and `X[t+12-52]` seasonal naive on identical known steps/cells. Do not add these custom metrics to API/UI; retain the existing full-lf UI card.
- [ ] Dispatch a fresh desktop/mobile browser subagent for Device: default h=13, paper h=26/39 offsets, world map, keyword/location/point controls, all tabs/play-pause, finite MAE and no overflow/POST/reload. Parent reviews and reruns verification after any scoped fix. A weak but faithfully measured fit is documented and does not block Task 2; technical/data/interface defects still block acceptance.

### Task 2: Pythonlib

**Files:**
- Modify: `web/datasets.py`, `web/static/app.js`, `run.sh`, `README.md`, `web/README.md`, `tests/web/test_author_trends.py`
- Create: `data/processed/pythonlib.csv.gz`, `pythonlib.meta.md`, `state/pythonlib.state.json.gz`

**Interfaces:**
- Consumes: Task 1's upstream loader/horizon/UI pattern.
- Produces: tested seven-keyword Python-library REPLAY dataset.

- [ ] Add failing config/tensor/API tests for seven exact keywords, 48 exact country IDs and 678×7×48. Check duplicate behavior with an independently derived known sample rather than last-value assignment.
- [ ] Verify RED, then import only Pythonlib; verify blob `d08c7841e2cd04ae3f7485af5a7818ac26bda5b5` and write source metadata with duplicate count/filter.
- [ ] Add only Pythonlib's spec/labels/bootstrap/docs; build exactly `python -m web.store pythonlib` and protect all previous snapshots.
- [ ] Pass focused/web/full suites and record fit + h=13 baseline metrics.
- [ ] Repeat fresh browser acceptance on Pythonlib, then rerun tests after any UI fix.

### Task 3: Programming

**Files:** same shared files as Task 2 plus `programming.csv.gz`, `programming.meta.md`, `state/programming.state.json.gz`.

**Interfaces:** consumes completed Tasks 1–2; produces nine-keyword language REPLAY dataset.

- [ ] Write failing 678×9×48/order/duplicate tests; duplicate rows include slightly different numbers, so assert the independently calculated sum, not average/dedup.
- [ ] Verify RED; import only Programming and verify blob `f251ccade5c32b278a4134e75b84e607eb991978` and source metadata.
- [ ] Wire only Programming, build exactly `python -m web.store programming`, then pass focused/web/full suites and record fit/baseline metrics.
- [ ] Repeat fresh browser acceptance and verification after any fix.

### Task 4: Chatapp

**Files:** same shared files as Task 2 plus `chatapp.csv.gz`, `chatapp.meta.md`, `state/chatapp.state.json.gz`.

**Interfaces:** consumes Tasks 1–3; produces eight-keyword social-app REPLAY dataset.

- [ ] Write failing 678×8×48/order tests and preserve the official tensor; this file has no filtered duplicate keys but still uses the same summing path.
- [ ] Verify RED; import only Chatapp and verify blob `a001284c0f8dfd8587753b2474b5d536c486595c` and source metadata.
- [ ] Wire only Chatapp, build exactly `python -m web.store chatapp`, pass suites and record fit/baseline metrics.
- [ ] Repeat fresh browser acceptance and verification after any fix.

### Task 5: VoD

**Files:** same shared files as Task 2 plus `vod.csv.gz`, `vod.meta.md`, `state/vod.state.json.gz`.

**Interfaces:** consumes Tasks 1–4; produces seven-keyword video/Giải trí REPLAY dataset.

- [ ] Write failing 678×7×48/order tests and independently assert Apple TV/US/2012-09-02 sum `2424.8347901895154`.
- [ ] Verify RED; import only VoD and verify blob `861c2f3779862320f6ce5fc56c58a09bc72890fa` and source metadata.
- [ ] Wire only VoD, build exactly `python -m web.store vod`, pass suites and record fit/baseline metrics.
- [ ] Repeat fresh browser acceptance and verification after any fix.

### Task 6: Final whole-change review and documentation

**Files:**
- Modify if review exposes defects: shared files and `tests/web/test_author_trends.py`.

**Interfaces:**
- Consumes: five independent accepted datasets and all build/metric/browser logs.
- Produces: trustworthy ten-dataset demo and final technical verdict.

- [ ] Update concise documentation with actual measured dimensions/metrics and the distinction between raw Trends volume, normalized fit and future MAE; do not invent accuracy claims.
- [ ] Run full regression suite, `git diff --check` and hash checks for all protected existing snapshots. Confirm all five imported blob IDs and state configs/dates/finite forecasts independently.
- [ ] Package the actual uncommitted feature diff for one fresh code reviewer. Fix Critical/Important findings with RED→GREEN tests; record deferred true minors.
- [ ] Leave one uvicorn server with all five new datasets ready on port 8766; report dataset order, actual metrics, limitations and verification evidence. No commit/push.

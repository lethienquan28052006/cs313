# Regime Matrices UI Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Let users inspect exact numeric `A[i][j]` and `D[i][j][j']` from any saved D-Tracker regime on the existing UI.

**Architecture:** Add a read-only regime-model endpoint and a numeric matrix card under **Bên trong mô hình**. The card follows the current step by default or pins any chosen regime independently of forecast state; rendering uses raw saved values rather than step `window_model`.

**Tech Stack:** FastAPI, NumPy, vanilla JavaScript/HTML/CSS; no new dependency.

**Spec:** `docs/superpowers/specs/2026-11-30-regime-matrices-design.md`

## Global Constraints

- `A` shape `(dk,dl)`, `D` shape `(dk,dl,dl)`; UI D rows are sources `j'`, columns destinations `j`, cell exactly `D[i][j][j']`.
- Use `StreamState.regimes[id].model`, never substitute `step.window_model`. No forecast/state mutation or rebuild.
- Full numeric precision on API, small coefficients must not display as zero, preserve source/destination semantics.
- Existing native uncommitted branch; no commit/push/git mutation/dependency install. No automatic writer during browser acceptance.
- Fresh browser subagent after implementation and after any UI fix; GET-only, at most two screenshots per round.
- Full tests and protected-data integrity after each task; no git commits despite generic checklist wording, each task ends with recorded verification evidence.

## Review Focus

- Regime kept across many steps: panel must still use regime model, not window candidate; Task 1 saved-value test and Task 2 follow/pinned browser checks.
- Significant small D coefficient: display scientific/significant digits, not zero; Task 1 raw API + Task 2 DOM/API comparison.
- D source/destination transposition error: Task 2 independently reads cells with source row/destination column.
- Pending regime response after step/dataset/manual selection changes: discard stale content/request; Task 2 browser checks.
- Mobile wide 4×4 table: scroll internally and never expand page width; Task 2 browser checks.

---

### Task 1: Saved-regime matrix endpoint

**Files:**
- Modify: `web/server.py`
- Create: `tests/web/test_regime_matrices.py`

**Interfaces:**
- Produces `GET /api/{ds}/regime/{id}`: `{id,start,end,ranks,A,D,key_groups,loc_groups,model_kind:"active_regime"}`. `-1` means latest. Invalid IDs return 404.

- [ ] Write `test_regime_endpoint_returns_saved_model_not_step_window`: compare both `0` and `-1` crypto payloads to independently loaded saved regime A/D/group models, ranks, shapes, nonnegative coefficients and metadata. Include invalid-ID and source-state SHA unchanged assertions. Use current live state dynamically rather than hardcoding fixed step counts.
- [ ] Run `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -p no:cacheprovider tests/web/test_regime_matrices.py -q`; expect 404/missing-route failure.
- [ ] Add only the endpoint. Read `StreamState.regimes[id].model` with `DTrackerModel.from_dict`; derive group labels through existing `group_labels` using same regime factors. Preserve full float list values and map dates using existing meta convention.
- [ ] Re-run focused tests, then full `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -p no:cacheprovider -q`. Verify no state write and update the plan ledger with RED→GREEN evidence.

### Task 2: Numeric matrix card, docs and acceptance

**Files:**
- Modify: `web/static/index.html`, `web/static/app.js`, `web/static/style.css`
- Modify: `tests/web/test_static_ui.py`, `web/README.md`, `docs/interfaces.md`

**Interfaces:**
- Uses Task 1 response unchanged. No model fitting.

- [ ] Add failing static DOM contract for regime selector, A/D modes, D K-group selector, header metadata/note and scrollable matrix table. Run focused static test and confirm missing IDs fail.
- [ ] Implement the new card. Default follows selected step regime; manual selection pins the panel only and survives tab switching until dataset/step changes. Add request-serial + content invalidation. Increment crypto `interactionSerial` on matrix actions. Render A directly and D transposed with source rows/destination columns plus same-regime group labels/members.
- [ ] Add significant/scientific formatting and exact full-value hovers. Keep 4×4 tables inside internal horizontal scroll on mobile; existing layouts/step/journey/mode/freshness guards remain unchanged.
- [ ] Document read-only API and D index direction. Run focused static + full suites, bash/diff-check and protected hashes. Restart only managed server with `CRYPTO_AUTO=0`.
- [ ] Delegate fresh browser acceptance: compare every A/D cell for two crypto regimes and one 4×4 author regime against saved API values; verify zero/small coefficients are not falsified, K-selector, follow/pin behavior, step/dataset reset, delayed responses, How/Overview selection preservation, mobile and other dataset regressions. Report zero console/network/writer errors and save at most two screenshots.
- [ ] Inspect any subagent edit, repeat focused/full suites + fresh affected browser. Request one fresh scoped final review; fix Critical/Important RED→GREEN without a second review. Record deferred minors/rulings and restore intended managed server with `CRYPTO_AUTO=1`.

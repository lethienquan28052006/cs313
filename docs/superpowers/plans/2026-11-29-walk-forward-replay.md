# Walk-forward Replay Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make Overview explain each precomputed D-Tracker forecast through manual known-window → forecast → actual comparison stages instead of leading with whole-dataset results.

**Architecture:** Reuse existing StepRecord step/series API responses and implement a finite presentation phase in vanilla JS. Move full historical rolling output into a closed native details section; guide the main chart/stats/map using the same state without new backend computation. Compare future actuals only after the user asks.

**Tech Stack:** HTML5, CSS3, vanilla JavaScript, Plotly, pytest DOM contracts, headless Chrome.

**Spec:** `docs/superpowers/specs/2026-11-29-walk-forward-replay-design.md`

## Global Constraints

- Backend state is already computed: no browser fitting or pretend live execution; label replay as `REPLAY · kết quả đã tính trước`.
- Do not alter datasets/model/state/API; no refresh/run stream/commit/push/new dependency.
- Preserve current outside-Overview analytic views and fallback behavior for all datasets.
- Future actuals may remain in the client API payload but must not appear in guided Overview before reveal. Masking is explanatory presentation, not a security boundary.
- Every browser verification is delegated after implementation to a fresh subagent with no POST/rebuild/data mutation.

## Review Focus

1. Leakage before reveal through chart/stats/map hover: browser tests inspect every Overview surface at each guided phase.
2. MAE mixes unknown futures: API-derived tests cover `k=horizon`, `0<k<horizon` and `k=0` using the exact first-k pairs and raw units.
3. Old request resets phase or returns out of order: interaction tests change dataset/step/keyword/location/horizon and assert phase/state identity.
4. Existing analytic view/full-history access lost: regression checks ensure How/Trend and optional full context still render after guided transitions.
5. Mobile keyboard/overflow regressions: fresh subagent tests all CTA transitions at desktop and mobile with actual clicks/focus and console/network audits.

---

### Task 1: DOM contract and guided replay implementation

**Files:**
- Modify: `web/static/index.html`, `web/static/style.css`, `web/static/app.js`, `tests/web/test_static_ui.py`, `web/README.md`

**Interfaces:**
- Consumes: existing `S.detail.series`, `future_known`, `window`, `horizon`, `horizon_date`, map and playback handlers.
- Produces: `S.journeyPhase` (0 known/1 predicted/2 revealed), reset-on-input-change behavior, action/previous handlers, comparison computation and optional full-history details.

- [ ] Extend the parsed-DOM contract with journey action/previous/phase/summary targets and `#fullHistory` around existing `#rollingPlot`; run to verify RED because the guided controls are absent.
- [ ] Run a read-only browser RED subagent: verify current full history/future actuals are visible before user reveal, so a three-stage test fails for the intended reason and can be repeated after implementation.
- [ ] Implement the finite phase and reset handlers, guided chart/stats/map masking, phase CTA/previous and comparison formula. Keep old How/Trend plot logic unchanged and move the existing global rolling chart into closed `#fullHistory`.
- [ ] Add concise Walk-forward/REPLAY documentation and compact responsive styling without new dependencies or a fake-running indicator.
- [ ] Run focused existing Python contracts plus full Python regression suite and `git diff --check`.

### Task 2: Independent interaction acceptance and final review

**Files:**
- Modify only if an actual browser defect requires it: files in Task 1.

**Interfaces:**
- Consumes: completed guided UI and current server/states.
- Produces: honest walk-forward behavior with evidence at complete/partial/zero-known futures.

- [ ] Dispatch a fresh browser subagent to run stage transitions, compare API-derived MAE/persistence, inspect all pre-reveal leaks, dataset/step/keyword/location/horizon reset behavior, full-history disclosure, map modes, other tabs and desktop/mobile overflow.
- [ ] Parent reviews evidence and any scoped UI fixes, then reruns focused/full suite and protected-data hash checks. Do not perform a duplicate browser round in the parent.
- [ ] Package the actual walk-forward diff for one fresh code reviewer. Address Critical/Important with RED→GREEN tests; record true minors separately.
- [ ] Keep the existing demo server updated on port 8766 and report usage, tests and any real limitations without claiming a fake backend computation.

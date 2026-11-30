# D-Tracker Aurora Lighting Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Redesign all three D-Tracker demo views into a low-copy, presentation-ready Aurora light experience without changing data, APIs or model behavior.

**Architecture:** Keep the existing FastAPI + static HTML/CSS/JavaScript + local Plotly application. Restructure the semantic shell for progressive disclosure, establish one CSS visual/motion system, and adapt existing rendering functions to shorter dynamic copy and the Aurora Plotly theme. Static contract tests protect DOM hooks and critical accessibility/offline requirements; a separate browser subagent validates real behavior and may fix issues.

**Tech Stack:** HTML5, CSS3, vanilla JavaScript, Plotly 2.35.2, Python 3.11+, pytest, headless Chrome.

**Spec:** `docs/superpowers/specs/2026-11-29-dtracker-aurora-lighting-design.md`

## Global Constraints

- Do not change algorithms, APIs, datasets, computed values or stream semantics.
- No React/Vite, CSS framework, remote font/asset or new frontend dependency.
- Keep all existing `$("id")` and Plotly targets valid unless every consumer is updated in the same task.
- Keep source, data limitations and live/replay state accessible; historical data must never be presented as live.
- Text must not infer causes; generated insight wording remains unchanged.
- Minimum WCAG AA text contrast, visible keyboard focus, keyboard-operable disclosure controls, and `prefers-reduced-motion` support.
- No JavaScript background animation loop; use lightweight CSS motion only.
- Do not install global dependencies, mutate data files, or run `git commit`/`git push`.
- Every headless-browser round belongs to a fresh subagent after implementation, per user request; that subagent may diagnose and fix redesign issues in its own session.
- Maximum four images per prompt; browser review should capture at most three screenshots per round.

## Review Focus

1. **Dynamic selectors after DOM restructure:** every literal `$("id")` in `app.js` must remain in `index.html`; pin with `test_js_id_targets_exist` in Task 1 and browser interactions in Task 4.
2. **Progressive disclosure hides required truth:** source, live/replay and Open-Meteo limitations must remain keyboard accessible; pin with `test_source_and_disclosure_landmarks` in Task 1 and keyboard checks in Task 4.
3. **Lighting makes text/data faint or motion unreadable:** require AA-oriented palette, visible focus and reduced-motion CSS in Task 2; pin with static CSS contracts and real viewport inspection in Task 4.
4. **Plotly controls break after visual changes:** map selection, modes, hidden-tab rendering, horizon/dataset switching and playback must still work; pin with the explicit browser interaction matrix in Task 4.
5. **Data refresh mutates the working tree during verification:** browser agents must not click refresh/run stream; API regression tests and no-refresh browser rules in Task 4 cover this.

---

### Task 1: Semantic Aurora shell and progressive disclosure

**Files:**
- Modify: `web/static/index.html`
- Create: `web/static/favicon.svg`
- Create: `tests/web/test_static_ui.py`

**Interfaces:**
- Consumes: existing IDs and `data-view` values used by `app.js`.
- Produces: stable Aurora landmarks `.ambient-light`, `.hero`, `.stage`, `.control-dock`, `.playback-dock`, `.explain`; disclosure targets `#moreInsights`, `#sentencesMore`, `#moreFlows`, `#arrowListMore`, `#jobDetails`, `#jobStatus`, `#dataNotes`, `#dataNoteText`; MAE targets `#maeValue` and `#maeCompare`; favicon `/static/favicon.svg`.

- [ ] **Step 1: Write failing static UI contract tests**

Create `tests/web/test_static_ui.py` using `pathlib`, `re` and `html.parser`, with three focused tests:

```python
def test_js_id_targets_exist():
    ids = set(re.findall(r'\$\("([A-Za-z][\w-]*)"\)', APP_JS.read_text()))
    assert ids <= parse_ids(INDEX_HTML)


def test_source_and_disclosure_landmarks():
    # Assert liveBadge, refreshBtn, dsSource, dataNotes, dataNoteText,
    # moreInsights, sentencesMore, jobDetails and jobStatus IDs exist.
    # Assert dataNotes contains source/modelled-data caution copy and
    # all three data-view values remain overview/how/trend.


def test_offline_favicon_and_no_remote_ui_dependencies():
    # Assert index references /static/favicon.svg, the file exists,
    # and local page/script/style assets do not point to http(s).
```

The parser should collect IDs from the real HTML, not a string fixture.

- [ ] **Step 2: Run tests and verify the new contract fails**

Run: `.venv/bin/python -m pytest tests/web/test_static_ui.py -q`

Expected: FAIL because the Aurora disclosure landmarks and favicon do not yet exist.

- [ ] **Step 3: Restructure `index.html` while retaining existing behavior hooks**

Implement the semantic layout described in Spec §7:

- Add inline SVG favicon and ambient Aurora layers.
- Shorten visible tab labels to `Tổng quan`, `Bên trong mô hình`, `Lan truyền`.
- Add the shared hero, compact control dock, stage wrappers and playback dock.
- Overview keeps map modes, location stats, AQI, mini forecast, rolling chart and timeline. Primary insight uses existing `#sentences`; additional generated sentences go into native `<details id="moreInsights">` with `#sentencesMore`.
- How keeps all six plots and current technical explanations, moving long copy into native `<details class="explain">`; keep a concise five-step rail.
- Trend keeps diffusion map, full cells table, regime and MAE plots. Add hidden-by-default `#moreFlows`/`#arrowListMore` for flows after the first three and big-number targets `#maeValue`/`#maeCompare`.
- Put update log inside `#jobDetails` with concise `#jobStatus`; errors must remain visible.
- Put full source/caution/cause-limitation text in keyboard-native `#dataNotes`; keep `#dsSource` visible or summarized beside it.
- Preserve every ID already consumed by the current JavaScript; new IDs may be empty until Task 3.

Use ordinary HTML details/summary rather than inventing a popover framework.

- [ ] **Step 4: Run static and existing web tests**

Run: `.venv/bin/python -m pytest tests/web -q`

Expected: PASS. If an old selector fails, restore the required hook rather than changing application logic.

---

### Task 2: Aurora visual system, responsiveness and accessible motion

**Files:**
- Modify: `web/static/style.css`
- Test: `tests/web/test_static_ui.py`

**Interfaces:**
- Consumes: all semantic classes and IDs produced by Task 1 plus current Plotly containers.
- Produces: CSS tokens `--aurora-cyan`, `--aurora-violet`, `--aurora-lime`, `--plot-grid`, `--surface-glass`; consistent states `.is-playing`, `.on`, `.active`, `.hidden`; responsive/reduced-motion behavior consumed by Task 3 and browser review.

- [ ] **Step 1: Add failing visual-system contract tests**

Add tests that read `style.css` and assert:

```python
def test_aurora_tokens_and_accessible_focus_exist():
    # All three --aurora-* tokens, --plot-grid and --surface-glass exist.
    # CSS contains :focus-visible and an outline/box-shadow focus treatment.


def test_responsive_and_reduced_motion_contracts_exist():
    # Breakpoints max-width: 960px and 640px exist.
    # @media (prefers-reduced-motion: reduce) exists and disables
    # animation/transition for ambient/decorative motion.


def test_ui_styles_do_not_load_remote_assets():
    # No @import or remote http(s) asset URL in style.css.
```

- [ ] **Step 2: Run tests and verify they fail**

Run: `.venv/bin/python -m pytest tests/web/test_static_ui.py -q`

Expected: FAIL on the new Aurora token and reduced-motion contracts.

- [ ] **Step 3: Implement the Aurora CSS system**

Replace the current admin-like visual treatment without changing Plotly data:

- Use a near-white blue/ivory background, low-opacity cyan–violet–lime radial light fields and a very faint grid/texture; no external image.
- Use dark navy primary text and dark enough secondary text. Keep body copy 15–16px, card headings 18–22px, hero 48–64px and key stats 40–56px on desktop.
- Use restrained glass cards (78–92% white opacity), soft broad shadows and subtle borders; main plot backgrounds remain readable.
- Create large presentation-style stage/map, compact chips/segments, active tab glow, visible focus rings and smooth disclosure styling.
- Highlight selected map/playback state through `.is-playing` and halo treatments; do not animate layout properties continuously.
- Animate ambient light only with slow CSS transforms (18–24s), and use short 300–450ms entrance transitions. Disable nonessential animation/transitions under reduced motion.
- At `<960px`, collapse hero stages to one column; at `≤640px`, disable sticky dock/header behavior, provide deliberate horizontal scrolling for dataset/tabs and keep body free of horizontal overflow. Interactive touch targets should be approximately 44px on mobile.
- Preserve `.hidden { display: none !important; }`, existing Plotly sizing and table overflow protection.

- [ ] **Step 4: Run static UI contracts**

Run: `.venv/bin/python -m pytest tests/web/test_static_ui.py -q`

Expected: PASS. Visual quality is intentionally verified in Task 4, not inferred from these tests.

---

### Task 3: Narrative JavaScript and Plotly lighting integration

**Files:**
- Modify: `web/static/app.js`
- Test: `tests/web/test_static_ui.py`

**Interfaces:**
- Consumes: Task 1 disclosure/MAE IDs, Task 2 CSS tokens, existing API shapes and state `S`.
- Produces: `syncHeroContext()`, `syncPlaybackState()`, `renderFlowList()`; updated `drawSentences`, `drawMae`, `loadDataset`, `startPlay`, `stopPlay`, `pollJob`, `layout`, `geo`, `drawMap`, and `drawDiffMap` behavior. Existing function `api(path, opts)` and all API URLs stay unchanged.

- [ ] **Step 1: Extend static source-contract tests for critical behavior**

Add narrow checks that prevent accidental loss of the new contracts, without pretending to execute JavaScript:

```python
def test_dynamic_views_keep_truthful_states_and_full_insights():
    # app.js still uses m.live to distinguish live vs replay copy.
    # drawSentences writes both sentences and sentencesMore.
    # drawDiffMap renders primary arrows plus arrowListMore.
    # startPlay/stopPlay call syncPlaybackState.


def test_plotly_theme_uses_css_tokens_and_preserves_unit_scale():
    # layout uses css("--plot-grid") and existing VALUE_SCALE remains.
    # drawMae populates maeValue and maeCompare using computed data.
```

These assertions should inspect the relevant function/source blocks, not execute JS or hardcode dataset results.

- [ ] **Step 2: Run tests and verify they fail**

Run: `.venv/bin/python -m pytest tests/web/test_static_ui.py -q`

Expected: FAIL on the newly required dynamic render targets.

- [ ] **Step 3: Implement concise dynamic narrative**

- Add `syncHeroContext()` to show the selected keyword, location count and forecast horizon in one compact line; call it after dataset/keyword/horizon changes.
- Dataset switch labels come from a small map keyed by current dataset IDs: `aq_hourly → Theo giờ`, `aq_daily → Theo ngày`, `covid → COVID`, `ecommerce → Mua sắm`. Retain full subtitles in `title` attributes.
- Keep explicit `LIVE · <last date>` only for `m.live`; use `REPLAY · Lịch sử` otherwise. Keep current refresh/run labels.
- `drawSentences()` places the first API-generated sentence in `#sentences`, all remaining sentences in `#sentencesMore`, and hides `#moreInsights` when there are no extras. Do not rewrite sentence content.
- `drawDiffMap()` calls `renderFlowList()` to place up to three flows in `#arrowList` and all extras in `#arrowListMore`, preserving the empty-state message and values.
- `pollJob()` updates `#jobStatus`, opens disclosure for running/error states, and leaves errors visible. Success may collapse after the existing delay.
- Keep source and static caution text synchronized in `#dsSource`/`#dataNoteText`; do not invent new model claims.

- [ ] **Step 4: Integrate Aurora Plotly styling without changing values**

- `layout()` reads text/grid/surface colors from CSS tokens and keeps transparent Plotly canvases, readable 12px+ tick fonts and consistent hover labels.
- `geo()` uses light land/ocean tones compatible with Aurora while retaining current projection and axis ranges.
- Keep `VALUE_SCALE` for pollutant interpretation and existing group colors; increase selected-marker halo with marker line width/color rather than inserting a new scatter trace, so click curve indices remain stable.
- Use slightly stronger actual/forecast/decomposition lines, subtle forecast shading, readable heatmap grids and restrained centroid/arrow glow. Preserve all values, tooltips, axes and rollings.
- `drawMae()` computes from the same filtered arrays as current code, writes the D-Tracker mean to `#maeValue`, and writes baseline/comparison context to `#maeCompare`. Handle empty/zero-baseline data with `–`, never NaN/Infinity or a false improvement claim.
- `startPlay()`/`stopPlay()` call `syncPlaybackState()` to toggle `.is-playing` and keep the existing play icon semantics.

- [ ] **Step 5: Run UI and API regression tests**

Run: `.venv/bin/python -m pytest tests/web -q`

Expected: PASS with no changes to API responses or data files.

- [ ] **Step 6: Run the full automated suite**

Run: `.venv/bin/python -m pytest -q`

Expected: PASS. If there is an unrelated pre-existing failure, capture the exact test and baseline evidence rather than changing model logic to force green.

---

### Task 4: Documentation and independent browser acceptance

**Files:**
- Modify: `web/README.md`
- Modify if browser defects require it: `web/static/index.html`, `web/static/style.css`, `web/static/app.js`, `tests/web/test_static_ui.py`

**Interfaces:**
- Consumes: complete Tasks 1–3, design spec, existing server/data.
- Produces: verified Aurora demo, updated UI documentation, browser acceptance report with at most three screenshots.

- [ ] **Step 1: Update concise UI documentation**

In `web/README.md`, replace stale visible tab names/descriptions with `Tổng quan`, `Bên trong mô hình`, `Lan truyền`; document that detailed explanations and logs use expandable controls and that the interface supports reduced motion. Keep API and data contracts unchanged.

- [ ] **Step 2: Run final local non-browser checks**

Run:

```bash
.venv/bin/python -m pytest tests/web -q
git diff --check -- web/static tests/web web/README.md docs/superpowers
```

Expected: pytest PASS and `git diff --check` no output. Confirm with `git status --short` that none of the pre-existing data files were modified by this work.

- [ ] **Step 3: Dispatch a fresh browser subagent for implementation acceptance**

Give the subagent the design spec, this Task 4 checklist and the current local server URL if still valid. Require it to use headless Chrome (restarting only uvicorn, never `run.sh`) and test:

- Desktop 1440×900 and 1280×800; mobile 390×844.
- All three tabs; no missing/empty Plotly after repeated tab switches.
- Overview map modes and map-point selection; keyword, location and horizon controls.
- Dataset switching including an historical dataset; LIVE/REPLAY copy remains truthful.
- Play/pause updates state and stops correctly; expansion of extra insights/flows, model explanations, source notes and job details.
- Keyboard tab/focus/details operation and reduced-motion emulation.
- Console errors, failed requests, page horizontal overflow, clipped/covered controls and unreadable text/glow.
- Do not click refresh/run stream and do not install dependencies or mutate data.
- Capture at most three screenshots total: desktop Overview, desktop How or Trend, and mobile Overview.

Authorize this browser subagent to fix any in-scope defects it finds, rerun the affected static tests, and repeat its own browser verification until the acceptance matrix passes or a genuine blocker remains.

- [ ] **Step 4: Review the subagent evidence and rerun verification after any fixes**

The parent agent reviews the subagent report/diff but does not perform a parallel headless-browser check. Rerun:

```bash
.venv/bin/python -m pytest tests/web -q
git diff --check -- web/static tests/web web/README.md docs/superpowers
```

Expected: PASS and clean diff check. Request one follow-up through the same browser subagent only if its report leaves a specific defect unresolved; use a fresh subagent for any separate later browser round.

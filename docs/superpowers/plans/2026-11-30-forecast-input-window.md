# Forecast Input Window Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Làm rõ input window và lịch sử ngay trước window trong card Dự báo, đồng thời xoá/đổi tên đúng các nội dung người dùng chỉ định mà không thay đổi model hay forecast.

**Architecture:** Giữ nguyên backend. `S.series` đã chứa raw history của đúng dataset/keyword/location; một helper frontend lấy prefix thật ngay trước `detail.window[0]`, còn shape/caption mới đánh dấu chính `detail.window` trên `journeyPlot`. Task 1 dọn DOM/copy và đặt caption placeholder; Task 2 thêm renderer và kiểm chứng behavior.

**Tech Stack:** FastAPI responses hiện có, vanilla JavaScript, Plotly 2.35.2, HTML/CSS, pytest static DOM contracts, Chrome/CDP GET-only acceptance.

**Spec:** `docs/superpowers/specs/2026-11-30-forecast-input-window-design.md`

## Global Constraints

- Không thay đổi API/backend/model/forecast values hoặc hành vi chọn \(h\); không thêm dependency.
- Chỉ xoá chữ khỏi UI, không xoá dataset/metadata nguồn. Giữ disclosure và rolling plot **Toàn cảnh toàn bộ dataset**.
- Input window dùng đúng `detail.window`; lịch sử bổ sung phải là raw values thật từ `S.series`, tối đa `min(24, max(1, floor(lc × 10%)))`, không backfill giả khi thiếu lịch sử.
- Giữ playback/MAE/geo/network/matrix behavior và responsive layout. Không page overflow mới.
- Làm trên native uncommitted tree; không commit/push/reset/rebase hoặc git mutation khác. Không worktree vì người dùng yêu cầu giữ công việc tại đây.
- Browser acceptance chỉ GET, scheduler-off và không refresh/rebuild/writer; bật lại `CRYPTO_AUTO=1` sau khi hoàn tất nếu trước đó đã tạm dừng với `running=false`.

## Review Focus

- Window ở đầu dataset hoặc chỉ có ít lịch sử hơn quota: hiển thị đúng số mốc có sẵn, kể cả 0, không tạo điểm giả. **Test:** Task 2 step begin/partial-history browser assertions.
- Đổi keyword/location/dataset trong lúc đọc chart: context phải thuộc raw `S.series` hiện tại, cùng window/date values, không giữ trace cũ. **Test:** Task 2 identity checks và static request/content guards hiện có.
- Đổi \(h\) ngắn/dài hoặc chuyển phase: vùng input ổn định theo `detail.window`, forecast vẫn \(h+1\), vùng forecast kết thúc đúng `horizon_date`. **Test:** Task 2 h1→max→default và phase 0→1→2.
- Xoá footer/journeyPhase label phá null selector hoặc mất loading/error: mọi `$()` target phải tồn tại; loading/error chuyển sang `journeyStep`, caption reset khi detail mới đang tải. **Test:** Task 1 DOM plus Task 2 console/error audit.
- Caption/mobile không được làm tràn trang hoặc che controls; mọi số liệu lịch sử phải numeric finite và endpoint đúng window không nhầm với horizon. **Test:** Task 2 390px overflow/hit test và per-point numeric identity.

---

### Task 1: Xoá nội dung, đổi heading Dự báo và đặt caption

**Files:**
- Modify: `web/static/index.html`
- Modify: `web/static/app.js` (chỉ source/footer/journey loading/reset selectors)
- Test: `tests/web/test_static_ui.py`

**Interfaces:**
- Produces: `<p id="journeyWindow" class="sub journey-window"></p>` ngay trước `#journeyPlot`; Task 2 ghi caption vào phần tử này.
- Removes: toàn bộ `<footer>`, `#dsSource/#fullSource/#dataNotes/#dataNoteText`, đoạn mô tả đầu `#fullHistory`, kicker/tiêu đề/subtitle cũ của journey heading.
- Loading/error tiếp tục dùng `#journeyStep`; `S.journeyPhase` và nút walk-forward không đổi.

- [ ] **Step 1: Viết/chỉnh static test RED**

  Thêm test yêu cầu `journeyWindow` tồn tại, heading chỉ còn `Dự báo`, không còn `<footer>`, `WALK-FORWARD REPLAY`, `Một bước dự báo`, `journeyPhase`, `<p>` “Đường xám là dữ liệu thật…”. Đổi landmark test bỏ source-footer IDs và hai prose assertions tương ứng, nhưng giữ `fullHistory`, `rollingPlot` và disclosure requirements.

- [ ] **Step 2: Chạy RED đúng lý do**

  Run: `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -p no:cacheprovider tests/web/test_static_ui.py -q`

  Expected: FAIL vì `journeyWindow` chưa tồn tại và các nội dung cần xoá còn hiện diện.

- [ ] **Step 3: Implement minimal DOM/selector cleanup**

  Xoá đúng các phần trong Interfaces. Giữ `<h2>Dự báo</h2>`, replay pill và journey controls. Đặt caption mới trước plot. Xoá hai assignment tới `dsSource/fullSource`; xoá mọi đọc/ghi `journeyPhase`. `resetJourney()` xoá caption cũ và đặt `journeyStep = "Đang tải dữ kiện…"`; `journeyError()` ghi lỗi vào `journeyStep`; `drawJourney()` không còn ghi text vào heading phase đã xoá.

- [ ] **Step 4: Verify GREEN và không null-selector**

  Run: `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -p no:cacheprovider tests/web/test_static_ui.py -q && node --check web/static/app.js && git diff --check -- web/static tests/web/test_static_ui.py`

  Expected: toàn bộ static tests PASS; JS syntax và diff check sạch. Task này chưa yêu cầu context/shape mới.

### Task 2: Input window shapes, raw history context, docs và acceptance

**Files:**
- Modify: `web/static/app.js` (`series`/`drawJourney` area only)
- Modify: `web/static/style.css` (caption/input-window presentation only)
- Modify: `web/README.md`
- Test: browser regression artifact dưới approved temp directory; không thêm dependency browser runner vào suite mặc định.

**Interfaces:**
- Consumes: Task 1 `#journeyWindow`; current `refreshAll()` đã tải `S.series` trước `loadDetail`; `detail.series.n_window`, `detail.window`, `detail.horizon_date`, `detail.horizon`.
- Produces: `journeyInputContext(detail) -> {x: string[], y: number[], count: number}`; `journeyInputShapes(detail) -> Plotly shape[]`.
- `count` là số mốc trước window; `x/y` gồm `count + 1` phần tử vì nối vào điểm thật đầu window. Không có lịch sử thì `{x: [], y: [], count: 0}`.

- [ ] **Step 1: Viết one-off real-Chrome behavior test RED**

  Tạo harness ngoài repo tại approved temp directory, dùng GET-only. Với AQ hourly/Crypto/Programming, yêu cầu caption range đúng, input rect đúng `detail.window`, context trace có số mốc thật đúng quota/availability và từng điểm khớp raw `S.series` trước `window[0]`; trace context kết thúc tại điểm đầu window. Kiểm forecast vẫn \(h+1\) và forecast rect kết thúc `horizon_date`.

  Chạy khi chưa có hai helper: FAIL vì caption/context/input rect chưa được render, không phải lỗi harness. Lưu bằng chứng RED tại `forecast-input-window-red.json` trong temp directory.

- [ ] **Step 2: Implement hai helpers và tích hợp drawJourney**

  `journeyInputContext(detail)` tìm `window[0]` trong `S.series.dates`; sliced end là index đầu window + 1, sliced start lùi tối đa quota nhưng không âm. Nếu index không tìm thấy/đầu dataset thì rỗng. Tạo một trace xám nhạt tên **Lịch sử trước input window**, giữ nguyên các trace `seriesTraces()` hiện có và prepend context nếu `count > 0`.

  `journeyInputShapes(detail)` trả rect từ `window[0]` tới `window[1]` cùng một vạch ở đầu window. `drawJourney()` dùng `journeyInputShapes(d).concat(cutShapes(d))`, giữ vạch/vùng forecast hiện có. Caption ghi `Input window: start → end · n_window unit · thêm count unit lịch sử`, dùng số liệu thực tế thay quota khi history bị giới hạn.

  Giữ `resetJourney()` xoá caption từ Task 1 để không lộ range cũ khi selection mới pending; `drawJourney()` luôn ghi lại caption theo detail hiện tại. Không refit, không gọi thêm API và không sửa `seriesTraces`/forecast values.

- [ ] **Step 3: CSS/docs tối thiểu và chạy lại behavior GREEN**

  Chỉ style caption/window nếu cần, wrapping trên mobile. Ghi trong `web/README.md` rằng raw history chỉ là context, không nằm trong input window; quota và zero-history behavior. Chạy lại cùng harness tới PASS và lưu `forecast-input-window-green.json`.

- [ ] **Step 4: Edge/identity/mobile acceptance**

  Cùng một fresh browser run kiểm: đầu dataset 0 context; partial history nếu có; đổi step/metric/location/dataset giữ context đúng identity; h1→max→default không đổi input values và vẫn đúng h+1; phase0→1→2/MAE giữ behavior; mobile 390px không page overflow và controls click được; matrix pin/network/geo smoke; 0 non-GET, 0 unexpected HTTP/network/console/page errors, no visible NaN/Infinity. State hashes trước/sau giống nhau và tối đa 2 PNG; không aesthetic claim nếu model không đọc ảnh.

- [ ] **Step 5: Full verification, scoped review và restore service**

  Run: `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -p no:cacheprovider -q && bash -n run.sh && node --check web/static/app.js && git diff --check -- web tests docs`

  Expected: toàn bộ tests PASS, syntax/diff checks sạch. Một fresh reviewer chỉ đọc diff Task 1–2 nêu trên; sửa Critical/Important bằng RED→GREEN và rerun affected browser. Một fresh browser acceptance cuối xuất `forecast-input-window-review-report.json`. Xác nhận protected/debug baseline hashes, sau đó live server chạy lại với `CRYPTO_AUTO=1`; ghi ledger/report paths. Không commit/push.

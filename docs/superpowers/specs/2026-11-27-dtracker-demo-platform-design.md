# Thiết kế: Nền tảng demo D-Tracker (docker compose up)

> Ngày: 2026-11-27 · Branch: `feat/reimplement-demo` · Paper: D-Tracker (KDD 2025, arXiv:2505.00242)

## 1. Mục đích và lý do

Mục tiêu là có một repo mà chỉ cần `docker compose up` là mở trình duyệt thấy demo chạy được, trên hai chủ đề **GTA VI** (theo quốc gia) và **Trường Giang** (theo tỉnh/thành VN). Phía sau là bản tự cài đặt D-Tracker (không copy code gốc), với CI/CD đủ chặt để mỗi lần push thực sự chứng minh được code còn đúng.

Đây là **bản của riêng chủ repo**. Các branch khác (`feat/quan-slides`, `exp/table3-repro`) chỉ dùng làm tham khảo, không phải ranh giới sở hữu của kế hoạch này. Không có `node` trên máy chủ dự án, nên toàn bộ build (kể cả frontend) phải chạy trong container.

## 2. Phạm vi và tiêu chí thành công

**Trong phạm vi:**
- `dtracker/`: bản cài đặt lại D-Tracker có API rõ ràng, có test.
- `demos/common/`: tải Google Trends, ghép thang đo bằng từ khóa neo, dựng tensor, validator **public** để sau cắm thêm dataset khác.
- Đợt này chỉ làm hai dataset: **`gta6`** và **`truong_giang`**.
- `web/`: API (FastAPI) giữ model và đẩy stream qua SSE; frontend (React + Vite) chỉ hiển thị.
- `docker compose up` khởi động được cả ba service, demo chạy ngay khi mở `localhost:3000`.
- CI trên GitHub Actions: lint, unit test, test hợp đồng API, build cả ba image, chạy smoke test bằng `docker compose up` trong CI.
- Hai config demo: `gta6` và `truong_giang`, có chế độ **phát lại theo tuần có nhãn "mô phỏng"**.

**Tiêu chí thành công:**
- Máy trắng, `git clone` + `docker compose up` → trong vòng vài phút thấy demo chạy, không cần đọc README.
- Mỗi PR bị chặn nếu bất kỳ test nào đỏ.
- Dữ liệu demo có `.meta.md` ghi rõ nguồn, ngày tải, bộ lọc News đã bật, và nhãn "mô phỏng" ở UI.

**Ngoài phạm vi đợt này:**
- Reproduce kết quả paper (Table 3, MAE/RMSE so với baseline). Đường `experiments/` vẫn để trống nhưng **định dạng dữ liệu tương thích** để sau cắm code gốc vào được.
- Real-time thật từ nguồn khác Google Trends.
- Trang tĩnh không cần server (ONNX trong trình duyệt).
- Đăng nhập, multi-user, database lịch sử lâu dài (dùng file precompute + cache, không cần Postgres).

## 3. Ràng buộc và điều không được làm

- Không copy code gốc vào repo (repo gốc không có license). Chỉ đọc để đối chiếu, ghi khác biệt vào `dtracker/README.md`.
- Không tuyên bố "real-time". Nhãn **"Phát lại mô phỏng (replay)"** phải hiện trên trang chạy stream.
- Không suy diễn nguyên nhân từ dữ liệu search. Văn bản UI chỉ nói "mức quan tâm".
- Với Trường Giang: **chỉ từ khóa trung tính**, không đưa tin đồn/đời tư vào slide, UI hay dataset metadata.
- Dữ liệu phải qua **bộ lọc search** của Google Trends (loại bỏ "News search"), và tuyên bố này phải **kiểm chứng được**: lưu file export thô kèm flag filter trong `data/raw/`, ghi SHA-256 vào `.meta.md`, UI hiển thị nguồn "Google Trends — tìm kiếm web (loại trừ News)".
- Không có tính năng upload dataset qua web. Thêm dataset mới = thêm config + file processed + chạy precompute (validator public là điểm cắm).
- Mọi service chạy được offline sau khi đã có dữ liệu; nếu Google Trends bị chặn lúc build thì dùng dữ liệu đã commit trong `data/processed/`.

## 4. Các phương án đã cân nhắc

1. **Worker + SSE, model ở server (đã chọn).** API giữ model, tính mỗi cửa sổ mới, đẩy trạng thái qua SSE; frontend chỉ render. Demo và CLI report khớp nhau vì cùng một đoạn code tính.
2. **ONNX trong trình duyệt, API chỉ phục vụ dữ liệu.** Tua/phát lại tức thì, server nhẹ, nhưng là bản implement thứ hai dễ lệch khỏi bản chính, debug chậm hơn. Loại.
3. **Precompute hết, frontend phát file ghi hình.** Chắc nhất nhưng không demo được streaming/đổi regime. Loại.

Phương án 1 có thêm một tính năng nhỏ: **xem lại các cửa sổ đã xử lý** (server giữ log trạng thái từng bước, frontend cho tua trong các bước đã qua). Đây là "tua" trên dữ liệu đã tính, không phải cho model chạy lại.

## 5. Kiến trúc

```
docker compose up
├── api        FastAPI + uvicorn  (port 8000)  →  /api/*, /events SSE
├── web        nginx phục vụ React build (port 3000) → proxy /api → api
└── precompute job (chạy 1 lần lúc khởi động, ghi volume)
```

- `precompute` đọc `data/processed/<dataset>.csv.gz`, dựng tensor, chạy `dtracker` trên cửa sổ trượt **offline** (dùng model nhanh của mình, không phải code gốc), ghi ra volume `state/<dataset>/steps.jsonl`. Trong lúc chờ, API vẫn trả lời với dữ liệu của các dataset đã có; nếu thiếu thì trả 503 kèm lý do rõ ràng.
- `api` đọc `steps.jsonl` rồi **phát lại**: mỗi `STEP_INTERVAL_MS` (mặc định 1500ms) đẩy một bản ghi qua SSE. Người xem thấy được forecast từng bước, diffusion matrix cập nhật, mốc regime switch hiện ra.
- Frontend mở SSE, vẽ: chuỗi quan tâm + forecast band, heatmap diffusion, timeline regime, bảng anomaly.
- Đổi config (GTA VI ↔ Trường Giang) = đổi query param `?dataset=`, không restart container.

Lý do chọn kiến trúc này: tách phần tính (nặng, chậm) khỏi phần phát (nhẹ, nhanh), `docker compose up` không bao giờ bị treo vì fit model, và smoke test trong CI chỉ cần chờ precompute xong rồi gọi `/api/health`.

## 6. Bản cài đặt lại `dtracker/`

Cấu trúc theo mô hình của code gốc (NTD → latent reaction–diffusion → ALS → MDL) nhưng viết lại, **tách module rõ ràng**:

| File | Nội dung | Test chứng minh |
|---|---|---|
| `dtracker/tensor.py` | `TensorStream`: CSV long-form → tensor (T,K,L), sắp xếp alphabet, min-max toàn tensor; `load_processed(path)` | shape, thứ tự nhãn, scale |
| `dtracker/reaction_diffusion.py` | `ReactionDiffusion`: `A (dk,dl)`, `D (dk,dl,dl)`, `X0`, `simulate(t)`, `forecast(len)` | trên data giả sinh từ hệ đã biết tham số → fit lại được trong sai số cho trước |
| `dtracker/factors.py` | NTD khởi tạo (`Wcore`, `Wkey`, `Wloc`), cập nhật ALS multiplicative cho `Wkey`/`Wloc` | rank-1 tổng hợp: `Wkey`/`Wloc` thu về đúng giá trị |
| `dtracker/seasonal.py` | STL + PARAFAC mùa vụ, chu kỳ 52 | chuỗi sin 52 tuần được bắt lại, amplitude sai lệch < 5% |
| `dtracker/outlier.py` | outlier thưa theo MDL (`costE`, `cost_unit`), có ngưỡng cố định test được | chèn spike 1 ô → đúng 1 outlier được chọn |
| `dtracker/mdl.py` | `costM`, `costE`, `costDB` cài lại đúng công thức paper (`cF=32`, `|W|` = số phần tử khác 0, σ = độ lệch chuẩn của residual) | so với công thức trên vài trường hợp tay tính |
| `dtracker/regime.py` | so cost "giữ model" vs "model mới", ngưỡng switch, ghi log switch | data giả đổi hẳn hệ số giữa chừng → switch được phát hiện và **không** switch khi dữ liệu ổn định |
| `dtracker/model.py` | `DTrackerModel.fit(Xc)` (ALS đến hội tụ), `forecast(h)`, `components()`, `diffusion()`; `DTrackerStream` chạy cửa sổ trượt, trả `StepRecord` | fit/forecast đúng shape; streaming không lỗi; tất định khi có seed |

**API công khai (cố định trong `dtracker/api.py`):**

```python
def fit_window(Xc: np.ndarray, *, dk: int, dl: int, ds: int,
               seasonal_period: int = 52, seed: int = 0) -> DTrackerModel
class DTrackerModel:
    def forecast(self, h: int) -> np.ndarray            # (h, K, L)
    def reconstruct(self) -> np.ndarray                 # (lc, K, L)
    def components(self) -> dict[str, np.ndarray]       # trend/seasonal/outlier
    def diffusion(self) -> np.ndarray                   # (dl, dl)
    def growth(self) -> np.ndarray                      # (dk, dl)
def run_stream(X: np.ndarray, *, lc: int, lf: int, step: int, **kw) -> Iterator[StepRecord]
```

`StepRecord` là dataclass (thuần JSON được) gồm `t`, `window`, `forecast`, `actual_available`, `components`, `diffusion`, `regime_switched`, `params`, `runtime_ms`, `simulated`. **Đây là hợp đồng giữa model, precompute và API.**

**Đợt này không làm RankUpdate ±1 (Algorithm 4).** `dk, dl, ds` cố định trong config của từng dataset; regime switch chỉ so cost "giữ model" vs "model mới fit trên cửa sổ hiện tại". Lý do: RankUpdate nhân số lần fit lên 6 lần mỗi switch, không cần thiết cho mục tiêu demo. Ghi vào phần "khác code gốc".

**Những điểm khác code gốc (ghi vào `dtracker/README.md`):**
- `dtracker.py` gốc dựa `lmfit` + `odeint` cho mỗi lần fit (chậm); bản mình dùng **RK4 trên trục thời gian rời rạc** và fit tham số bằng `scipy.optimize.least_squares` với biên (tương đương `bounds` của lmfit), **Jacobian analytic** (đạo hàm ODE theo `A`, `D`, `X0` được tích phân song song với forward pass) để chạy nhanh trong CI. Reproduce khớp số với paper không thuộc đợt này.
- Không có RankUpdate ±1.
- Được phép clone code gốc vào `third_party/D-Tracker/` để **so kết quả local**, nhưng kết quả/không commit, không copy code.
- Outlier dùng ngưỡng MDL, nhưng có tham số `max_outliers` để cấu hình qua config.

## 7. Dữ liệu (`demos/common/`)

**Tải dữ liệu:**

```
python -m demos.common.fetch --config demos/gta6/config.toml
python -m demos.common.fetch --config demos/truong-giang/config.toml
```

- Mỗi config TOML gồm: `keywords`, `anchor` (từ khóa neo), `geos`, `months = 6`, `search_filter = "search"` (loại News).
- Tải theo lô ≤ 5 từ khóa, ghép thang bằng anchor (tỉ lệ tuyến tính giữa các lô), ghi `data/raw/<dataset>/...` (kể cả file export thô có flag filter) và `data/processed/<dataset>.csv.gz` + `.meta.md`.
- `.meta.md` ghi: URL/truy vấn đã dùng, flag `search_filter`, SHA-256 của file thô, phiên bản `pytrends`, ngày tải, danh sách geo bị bỏ vì toàn 0. Nếu bị chặn: dừng, in lỗi rõ ràng, **không tạo** file processed; người dùng chuyển sang tải tay.

**Validator public (`demos/common/validate.py`):**

```python
def validate_processed(path: str | Path, *, config_path: str | Path | None = None) -> ValidationReport
```

Kiểm: đúng cột `date,volume,query,geo`; không thiếu ô (thiếu → 0); không NaN; volume ∈ [0,100]; date đều theo tuần; query/geo khớp config; mỗi geo có dữ liệu không-toàn-0; số tuần đủ cho `lc + lf`. Trả danh sách lỗi, **không raise**. API dùng cùng validator khi nạp dataset. Đây là điểm cắm dataset mới: thêm config + file processed, chạy `validate` xanh là dùng được.

**Quy ước cửa sổ cho demo:**

- **Khoảng dữ liệu: 6 tháng gần nhất** (tính từ ngày fetch, khoảng 26 tuần), để người xem thấy ngay cú sốc recent (Trường Giang: đỉnh từ tháng 9/2026; GTA VI: các mốc gần ngày phát hành 19/11/2026).
- **`lc = 26`, `lf = 4`, `step = 2`** (trượt mỗi 2 tuần để đủ số bước trên dữ liệu ngắn). Mọi giá trị ghi vào `.meta.md` và lên UI.
- Nhờ dữ liệu ngắn, mỗi lần fetch chỉ cần vài lô Google Trends (≤5 từ khóa/lô), giảm nguy cơ bị chặn.

**Nghĩa của forecast trong demo (chốt):** tại bước `t`, model chỉ thấy `X[t-lc : t]`, dự báo `X[t : t+lf]`; khi cửa sổ trượt tới `t+step`, toàn bộ `step` tuần mới đã biết được dùng để **chấm điểm** dự báo trước đó (so sánh dự báo với thực tế). Đây đúng là cách paper đánh giá, và là thứ frontend vẽ: đường dự báo + điểm thực tế + sai số từng tuần. `StepRecord.forecast` có shape `(lf, K, L)`; `StepRecord.actual_available` cho biết những tuần nào đã có thực tế để so.

**Nhãn "simulated":** nghĩa là *dữ liệu là lịch sử, được phát lại theo nhịp*, không phải luồng live. Gửi ở **mọi** SSE frame, không chỉ frame đầu.

## 8. API (`web/api/`)

| Endpoint | Mô tả |
|---|---|
| `GET /api/health` | `{status, datasets_ready, version}` |
| `GET /api/datasets` | danh sách dataset đã precompute, kèm `meta` (khóa, geo, thời gian, lc/lf/step) |
| `GET /api/datasets/{name}/steps` | log đã tính (cho tính năng tua lại), dạng mảng `StepRecord` |
| `GET /api/datasets/{name}/stream?interval_ms=1500&from=0` | SSE, phát từng `StepRecord`, có `event: step`, `event: regime`, `event: done` |

**Hợp đồng SSE (chốt):**
- Mọi frame có `id: <index>` và `data` chứa `"simulated": true` — **mọi frame**, không chỉ frame đầu.
- `?from=<index>` tua tới index đó; `Last-Event-ID` header (khi trình duyệt tự reconnect) được ưu tiên và resume từ frame kế tiếp, không phát lại từ 0.
- `event: regime` phát bổ sung ngay sau `event: step` có `regime_switched: true`.
- `event: done` ở cuối; server không đóng kết nối sớm.
- `steps.jsonl` được ghi **atomic** (`os.replace` từ file tạm), nên API không bao giờ đọc file dở; nếu file thiếu hoặc invalid → `503` kèm `{"detail": "precompute chưa xong cho <name>"}`.
- Không có endpoint upload.

Frontend: React + Vite + TypeScript. Lúc build chỉ cần container `node`; ở dev máy không có `node` thì vẫn dùng container. Bố cục ban đầu (chưa phải thiết kế cuối):
- Header: tên dataset, nhãn **REPLAY (mô phỏng)** kèm dòng nguồn "Google Trends — tìm kiếm web (loại trừ News)", chọn GTA VI / Trường Giang.
- Mặc định mở ở **cuối chuỗi** (tua ngay tới các bước gần hiện tại) để người xem thấy ngay cú sốc; nút "xem từ đầu" tua về index 0.
- Trái: chuỗi quan tâm theo từ khóa/geo + đường forecast + band.
- Giữa: heatmap diffusion (geo × geo).
- Phải: timeline regime, danh sách outlier, thông số `A`, `D`.
- Dưới: thanh bước (tua các bước đã xử lý).

## 9. Docker

- `Dockerfile.api`: Python 3.11-slim, cài `requirements` đã pin, chạy precompute lúc start (service `precompute`) rồi uvicorn.
- `Dockerfile.web`: stage 1 `node:22-alpine` build Vite, stage 2 `nginx:alpine` phục vụ `dist/` + proxy `/api`.
- `docker-compose.yml`: volume `dtracker_state:/state`; `depends_on: precompute: condition: service_completed_successfully`.
- `.env.example`: `STEP_INTERVAL_MS`, `DATASETS=gta6,truong_giang`.
- Healthcheck cho `api` và `web`; `docker compose up --wait` phải trả success.

## 10. CI/CD (GitHub Actions)

`ci.yml` chạy trên PR và push `main`:
1. `lint`: `ruff check`, `ruff format --check`, `mypy dtracker`.
2. `test`: `pytest -q` (unit + fake-data test), chạy trên Python 3.11.
3. `test-web`: Vitest cho các component và hook SSE.
4. `docker`: `docker compose build`, `docker compose up -d --wait` với dữ liệu mẫu nhỏ commit sẵn (`tests/fixtures/demo_small/`), chạy `scripts/smoke.sh` (curl health, mở SSE nhận ≥3 bản ghi, so khớp schema), rồi `docker compose down`.
5. `schema-check`: validate mọi `StepRecord` trong fixtures bằng JSON Schema commit sẵn → bắt lệch hợp đồng giữa model và API trước khi merge.

`deploy.yml` (tuỳ chọn, chỉ chạy khi push tag): build và push image lên GHCR. Không deploy tự động nếu chủ repo không cấu hình secret.

Tất cả check là required branch protection. Không có check "advisory".

## 11. Tổ chức công việc và worktree

- Công việc làm trên `feat/reimplement-demo` (hiện tại).
- **Frontend giao cho 1 sub-agent (model kimi k3.1 pro)** chạy trong **worktree riêng** (ví dụ `../cs313-web`). Sub-agent nhận: spec §8 (endpoint, shape `StepRecord`), JSON Schema, `tests/fixtures/demo_small/steps.jsonl`, và bản nháp layouts. Sub-agent **không** sửa `dtracker/`, `demos/`, `web/api/`.
- Hợp đồng giữa hai bên là **JSON Schema** và **fixture**; frontend dựng trước với fixture, khi API xong thì đổi base URL, không phải sửa logic.

## 12. Rủi ro

| Rủi ro | Ảnh hưởng | Giảm thiểu |
|---|---|---|
| Google Trends chặn `pytrends` | Không tải được dữ liệu | Tải sớm; commit dữ liệu đã xử lý; fail rõ ràng |
| Dữ liệu GTA VI tăng đồng loạt toàn cầu → không thấy lan truyền | Demo mất phần "diffusion" | Nếu vậy, trình bày như một finding (đúng như README đã ghi) + có `ai_chatbot` dự phòng |
| Tín hiệu Trường Giang nhiều nhiễu từ tin tức | Diễn giải sai | Đã bật bộ lọc search; UI chỉ nói "mức quan tâm" |
| Precompute chậm (fit nhiều cửa sổ) | `docker compose up` treo lâu | Dữ liệu 6 tháng + `lc=26, lf=4, step=2` (≈12 bước/dataset), Jacobian analytic, volume cache; CI dùng fixture nhỏ |
| File thô Google Trends bị chặn hoặc không có flag filter | Không chứng minh được "chỉ search" | Lưu file thô + SHA-256 ngay khi tải; nếu không lấy được thì tải tay và ghi chú lý do |
| Sub-agent frontend lệch hợp đồng | Tích hợp tốn thời gian | Schema + fixture là nguồn sự thật duy nhất; CI `schema-check` |
| Trùng tên với schema dữ liệu của code gốc | Demo không chạy được bằng code gốc | Không nằm trong đợt này; ghi chú trong `experiments/README.md` để sau đối chiếu |

## 13. Phần để người thực hiện tự quyết

- Chi tiết vẽ UI (màu, bố cục cuối) — thuộc sub-agent frontend.
- Có dùng `pytrends` hay gọi thẳng endpoint Google Trends — chọn cái chạy ổn định hơn ở thời điểm làm.
- Các hằng số nhỏ (epsilon, max iterations, seed) — chọn hợp lý và ghi vào `dtracker/README.md`.
- Cách ghép thang đo giữa các lô (tỉ lệ tuyến tính hay lấy geo phổ biến nhất làm mốc) — thử cả hai trên dữ liệu thật, chọn cái sai số nhỏ hơn, ghi lại lựa chọn.

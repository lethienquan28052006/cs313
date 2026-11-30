# Nền tảng demo D-Tracker — Kế hoạch triển khai

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Repo chỉ cần `docker compose up` là có demo stream (có nhãn mô phỏng) cho GTA VI và Trường Giang, dựa trên bản tự cài đặt D-Tracker, có CI chặn mọi thay đổi làm lệch hợp đồng dữ liệu.

**Architecture:** `precompute` job tính trước toàn bộ `StepRecord` cho từng dataset và ghi `steps.jsonl` (atomic); `api` (FastAPI) phát lại qua SSE; `web` (React build tĩnh trên nginx) chỉ render. Hợp đồng duy nhất giữa ba bên là JSON Schema `StepRecord` + fixture `tests/fixtures/demo_small/steps.jsonl`.

**Tech Stack:** Python 3.11, numpy, scipy, statsmodels (STL), pandas; FastAPI + uvicorn; React 18 + Vite + TypeScript + Vitest; Docker Compose; GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-11-27-dtracker-demo-platform-design.md`

## Global Constraints

- Không copy code gốc. Chỉ clone `third_party/D-Tracker/` để so local; không commit.
- Không tuyên bố real-time. Mọi SSE frame có `"simulated": true`.
- Văn bản UI chỉ nói "mức quan tâm", không suy diễn nguyên nhân.
- Trường Giang: chỉ từ khóa trung tính (Trường Giang, Nhà ba tôi một phòng, 2 ngày 1 đêm, Trấn Thành).
- Dữ liệu: Google Trends filter `search`, lưu file thô + SHA-256 vào `.meta.md`.
- Cửa sổ demo: 6 tháng, `lc=26`, `lf=4`, `step=2`, `seasonal_period=52`.
- `dk, dl, ds` cố định trong config từng dataset; không có RankUpdate.
- Không có endpoint upload.
- Python 3.11, kết quả tất định khi truyền `seed`.
- Mọi build frontend chạy trong container `node:22-alpine`; không giả định có `node` trên máy.

## Review Focus

- **Dataset ngắn:** `lc=26` nhỏ hơn `seasonal_period=52` → STL/PARAFAC mùa vụ không xác định trên một chu kỳ. Kỳ vọng: pipeline không crash và `ds` tự về 0 khi không đủ dữ liệu cho 1 chu kỳ 52 tuần. Test ở Task 6.
- **Geo toàn 0 hoặc geo gần như không có dữ liệu:** Google Trends trả 0 liên tục → min-max toàn tensor ok, nhưng khuếch tán chia 0. Kỳ vọng: geo toàn 0 bị loại từ `fetch`, validator báo lỗi nếu còn.
- **Dataset thiếu tuần giữa chừng:** Google Trends đôi khi bỏ tuần → validator phải báo lỗi chứ không để tensor lệch trục.
- **`steps.jsonl` bị ngắt khi đang ghi (container bị kill):** API phải trả 503, không trả 500 hay dữ liệu một nửa.
- **SSE reconnect:** `Last-Event-ID` phải resume đúng chỗ, không phát lại từ index 0 và không mất frame.

---

### Task 1: Khung dự án, dependency pin, tooling

**Files:**
- Create: `pyproject.toml`, `requirements.txt`, `.python-version`, `Makefile`, `.gitignore`
- Test: `tests/test_smoke.py`

**Interfaces:**
- Produces: `pytest`, `ruff`, `mypy` chạy được; `make test` là lệnh chuẩn.

- [ ] **Step 1: Viết test khói**

```python
# tests/test_smoke.py
import dtracker

def test_package_imports():
    assert dtracker is not None
```

- [ ] **Step 2: Chạy, xác nhận fail**

Run: `pytest tests/test_smoke.py -q`
Expected: FAIL `ModuleNotFoundError: No module named 'dtracker'`

- [ ] **Step 3: Tạo `dtracker/__init__.py` (rỗng), `pyproject.toml` (pin `numpy>=1.26,<2.1`, `scipy>=1.11`, `pandas>=2.2`, `statsmodels>=0.14`; ruff config line-length 100; mypy `strict` cho `dtracker/`), `requirements.txt` (pin bằng `==`), `Makefile` với `test`, `lint`, `typecheck`, `fmt`.

- [ ] **Step 4: Chạy toàn bộ**

Run: `make lint typecheck test`
Expected: PASS cả ba; `ruff format --check` sạch.

- [ ] **Step 5: Commit**

```bash
git add pyproject.toml requirements.txt .python-version Makefile .gitignore dtracker/__init__.py tests/test_smoke.py
git commit -m "chore: project skeleton, pinned deps, lint/test tooling"
```

---

### Task 2: JSON Schema `StepRecord` và fixture hợp đồng

**Files:**
- Create: `schemas/step_record.schema.json`, `scripts/check_schema.py`, `tests/fixtures/demo_small/steps.jsonl`
- Test: `tests/test_schema.py`

**Interfaces:**
- Produces: schema là nguồn sự thật cho frontend. `StepRecord` fields: `index:int, t:str(ISO date), window:[[[float]]], forecast:[[[float]]], actual_available:[[[bool]]], components:{trend,seasonal,outlier}, diffusion:[[float]], growth:[[float]], regime_switched:bool, params:{A,D,X}, runtime_ms:float, simulated:bool`.

- [ ] **Step 1: Viết test**

```python
# tests/test_schema.py
import json
from pathlib import Path
from scripts.check_schema import validate_line, load_schema

def test_fixture_lines_are_valid():
    schema = load_schema()
    lines = Path("tests/fixtures/demo_small/steps.jsonl").read_text().splitlines()
    assert len(lines) >= 3
    for line in lines:
        assert validate_line(json.loads(line), schema) == []

def test_rejects_missing_simulated():
    schema = load_schema()
    rec = json.loads(Path("tests/fixtures/demo_small/steps.jsonl").read_text().splitlines()[0])
    del rec["simulated"]
    assert any("simulated" in e for e in validate_line(rec, schema))
```

- [ ] **Step 2: Chạy, xác nhận fail** — `pytest tests/test_schema.py -q` → FAIL (module chưa có).

- [ ] **Step 3: Viết schema (JSON Schema draft 2020-12) và `scripts/check_schema.py` với `load_schema() -> dict` và `validate_line(record: dict, schema: dict) -> list[str]` (trả danh sách lỗi, không raise). Tạo fixture `steps.jsonl` gồm 3 dòng dữ liệu giả hợp lệ (shape 26×2×2 window, 4×2×2 forecast) — tay viết, tất định.

- [ ] **Step 4: Chạy, xác nhận pass** — `pytest tests/test_schema.py -q` → PASS 2.

- [ ] **Step 5: Commit**

```bash
git add schemas/ scripts/check_schema.py tests/fixtures/demo_small/steps.jsonl tests/test_schema.py
git commit -m "feat: StepRecord JSON schema and contract fixture"
```

---

### Task 3: Tensor từ CSV processed

**Files:**
- Create: `dtracker/tensor.py`
- Test: `tests/dtracker/test_tensor.py`

**Interfaces:**
- Consumes: không.
- Produces: `load_processed(path: Path) -> TensorData` với `TensorData(data: np.ndarray (T,K,L), dates: list[str], keywords: list[str], geos: list[str])`. Thứ tự `keywords`/`geos` sắp theo alphabet; `data` min-max toàn tensor về [0,1].

- [ ] **Step 1: Viết test**

```python
# tests/dtracker/test_tensor.py
import numpy as np, pandas as pd, gzip
from dtracker.tensor import load_processed

def _write(tmp_path, rows):
    df = pd.DataFrame(rows, columns=["date", "volume", "query", "geo"])
    p = tmp_path / "d.csv.gz"
    df.to_csv(p, index=False, compression="gzip")
    return p

def test_shape_and_alphabetical_order(tmp_path):
    p = _write(tmp_path, [
        ("2026-01-04", 10, "zeta", "US"), ("2026-01-04", 0, "alpha", "US"),
        ("2026-01-04", 20, "zeta", "VN"), ("2026-01-11", 5, "zeta", "US"),
        ("2026-01-11", 0, "alpha", "US"), ("2026-01-11", 0, "zeta", "VN"),
    ])
    td = load_processed(p)
    assert td.keywords == ["alpha", "zeta"]
    assert td.geos == ["US", "VN"]
    assert td.data.shape == (2, 2, 2)

def test_minmax_whole_tensor(tmp_path):
    p = _write(tmp_path, [
        ("2026-01-04", 10, "a", "US"), ("2026-01-04", 20, "a", "VN"),
        ("2026-01-11", 0, "a", "US"), ("2026-01-11", 5, "a", "VN"),
    ])
    td = load_processed(p)
    assert td.data.min() == 0.0 and td.data.max() == 1.0
    assert td.data[0, 0, 1] == 1.0

def test_missing_cell_rejected(tmp_path):
    p = _write(tmp_path, [("2026-01-04", 1, "a", "US")])
    try:
        load_processed(p)
        raise AssertionError("should have raised")
    except ValueError as e:
        assert "missing" in str(e).lower()
```

- [ ] **Step 2: Chạy, xác nhận fail** — `pytest tests/dtracker/test_tensor.py -q` → FAIL import.

- [ ] **Step 3: Cài `load_processed`** — đọc CSV long, pivot `(date, query, geo)`, kiểm ô thiếu → raise `ValueError("missing (date, query, geo) cells: N")`, sắp xếp nhãn, min-max toàn tensor.

- [ ] **Step 4: Chạy, xác nhận pass** — `pytest tests/dtracker/test_tensor.py -q` → PASS 3.

- [ ] **Step 5: Commit** — `git commit -m "feat(dtracker): load long-form CSV into min-max tensor"`

---

### Task 4: Hệ phản ứng–khuếch tán (simulate + fit)

**Files:**
- Create: `dtracker/reaction_diffusion.py`
- Test: `tests/dtracker/test_reaction_diffusion.py`

**Interfaces:**
- Produces: `simulate(A, D, X0, t)` với `A:(dk,dl)`, `D:(dk,dl,dl)`, `X0:(dk,dl)`, `t:(T,)` → `(T,dk,dl)`; ODE `dw_i/dt = A_i*w_i + Σ_j D_ij*max(w_j - w_i, 0)`; tích phân RK4. `fit(A0,D0,X0,t, target, *, fixed_D=False) -> tuple[A,D,X0]` dùng `scipy.optimize.least_squares` với Jacobian analytic qua phương trình biến phân.

- [ ] **Step 1: Viết test**

```python
# tests/dtracker/test_reaction_diffusion.py
import numpy as np
from dtracker.reaction_diffusion import simulate, fit

def test_zero_diffusion_is_exponential():
    A = np.array([[-0.5, 0.3]]); D = np.zeros((1, 2, 2)); X0 = np.array([[0.1, 0.1]])
    t = np.linspace(0, 1, 51)
    out = simulate(A, D, X0, t)
    assert np.allclose(out[:, 0, 0], 0.1 * np.exp(-0.5 * t), atol=1e-3)

def test_fit_recovers_known_params():
    rng = np.random.default_rng(0)
    A = np.array([[0.4, -0.2]]); D = np.array([[[0.0, 0.9], [0.6, 0.0]]]); X0 = np.array([[0.05, 0.02]])
    t = np.linspace(0, 1, 60)
    target = simulate(A, D, X0, t)
    A_hat, D_hat, X_hat = fit(np.zeros_like(A), np.zeros_like(D), X0 * 2, t, target)
    assert np.allclose(A_hat, A, atol=0.05)
    assert np.allclose(D_hat, D, atol=0.05)

def test_fixed_D_keeps_D():
    D0 = np.zeros((1, 2, 2))
    t = np.linspace(0, 1, 30)
    target = simulate(np.array([[0.1, 0.1]]), D0, np.array([[0.1, 0.1]]), t)
    _, D_hat, _ = fit(np.zeros((1, 2)), D0, np.ones((1, 2)) * 0.05, t, target, fixed_D=True)
    assert np.allclose(D_hat, 0.0)
```

- [ ] **Step 2: Chạy, xác nhận fail** — `pytest tests/dtracker/test_reaction_diffusion.py -q` → FAIL import.

- [ ] **Step 3: Cài `simulate` và `fit`** — RK4 với 8 bước nội bộ mỗi khoảng chia `t`; `least_squares` với `jac` analytic (biến phân `dW/dθ`), `bounds`: `A ∈ [-2,2]`, `D ∈ [0,1]`, `X0 ∈ [1e-4, 0.15]`, đường chéo `D` cố định 0.

- [ ] **Step 4: Chạy, xác nhận pass** — `pytest tests/dtracker/test_reaction_diffusion.py -q` → PASS 3, thời gian < 10s.

- [ ] **Step 5: Commit** — `git commit -m "feat(dtracker): reaction-diffusion simulator and bounded fit"`

---

### Task 5: Chi phí MDL

**Files:**
- Create: `dtracker/mdl.py`
- Test: `tests/dtracker/test_mdl.py`

**Interfaces:**
- Produces: `trend_cost(A,D,X0,Wkey,Wloc, cF=32, tol=1e-3) -> float`, `seasonal_cost(Stime,Skey,Sloc, cF=32, tol=1e-3) -> float`, `outlier_cost(Xo,...)`, `costM(model) -> float`, `costE(X, Y) -> float` (âm log-likelihood Gauss với σ = std của residual, sàn `1e-10`), `costDB(models) -> float`, `costMdl(costM_, costE_) -> float`.

- [ ] **Step 1: Viết test**

```python
# tests/dtracker/test_mdl.py
import numpy as np
from dtracker import mdl

def test_trend_cost_counts_nonzeros():
    A = np.array([[0.0, 0.5]]); D = np.zeros((1, 2, 2)); X0 = np.ones((1, 2)) * 0.1
    Wkey = np.ones((3, 1)); Wloc = np.ones((4, 1))
    expected = (1 * (np.log(1) + np.log(2) + 32)
                + 2 * (np.log(1) + np.log(2) + 32)
                + 2 * (np.log(3) + np.log(1) + 32)
                + 4 * (np.log(4) + np.log(1) + 32))
    assert abs(mdl.trend_cost(A, D, X0, Wkey, Wloc) - expected) < 1e-9

def test_costE_zero_for_perfect_fit():
    X = np.random.default_rng(0).random((4, 2, 2))
    assert mdl.costE(X, X) < mdl.costE(X, X * 0.5)

def test_outlier_population_increases_costM():
    from types import SimpleNamespace
    base = SimpleNamespace(A=np.zeros((1, 1)), D=np.zeros((1, 1, 1)), X=np.zeros((1, 1)),
                           Wkey=np.zeros((2, 1)), Wloc=np.zeros((2, 1)),
                           Stime=np.zeros((2, 1)), Skey=np.zeros((2, 1)), Sloc=np.zeros((2, 1)),
                           Xo=np.zeros((2, 2, 2)))
    sparse = SimpleNamespace(**{**base.__dict__, "Xo": np.ones((2, 2, 2))})
    assert mdl.costM(sparse) > mdl.costM(base)
```

- [ ] **Step 2: Chạy, xác nhận fail** — FAIL import.

- [ ] **Step 3: Cài theo công thức paper** (`cF=32`, số phần tử khác 0 theo `|w|>tol`).

- [ ] **Step 4: Chạy, xác nhận pass** — PASS 3.

- [ ] **Step 5: Commit** — `git commit -m "feat(dtracker): MDL model and encoding costs"`

---

### Task 6: Trend factors (NTD + ALS)

**Files:**
- Create: `dtracker/factors.py`
- Test: `tests/dtracker/test_factors.py`

**Interfaces:**
- Produces: `init_factors(Xd, dk, dl) -> FactorState(core, Wtime, Wkey, Wloc)`; `update_Wkey(Xd, Wcore, Wkey, Wloc, eps=1e-4) -> Wkey`; `update_Wloc(...)`; `reconstruct(Wcore, Wkey, Wloc) -> (T,K,L)` dùng `np.einsum`.

- [ ] **Step 1: Viết test**

```python
# tests/dtracker/test_factors.py
import numpy as np
from dtracker.factors import reconstruct, update_Wkey, update_Wloc

def test_reconstruct_rank1_exact():
    T, K, L = 5, 3, 4
    Wcore = np.random.default_rng(0).random((T, 1, 1))
    Wkey = np.array([[0.5], [1.0], [2.0]]); Wloc = np.array([[1.0], [0.5], [0.25], [2.0]])
    X = reconstruct(Wcore, Wkey, Wloc)
    expected = Wcore[:, 0, 0][:, None, None] * Wkey[:, 0][None, :, None] * Wloc[:, 0][None, None, :]
    assert np.allclose(X, expected)

def test_Wkey_update_moves_toward_data():
    rng = np.random.default_rng(1)
    Wcore = rng.random((6, 1, 2)); Wloc = rng.random((4, 2))
    Wkey = np.ones((3, 1)); Wkey[1] = 0.1
    Xd = rng.random((6, 3, 4))
    new = update_Wkey(Xd, Wcore, Wkey, Wloc)
    assert new.shape == Wkey.shape and np.all(new >= 0)
```

- [ ] **Step 2: Chạy, xác nhận fail** — FAIL import.

- [ ] **Step 3: Cài** — multiplicative ALS như code gốc (số dương + eps), `init_factors` dùng `tensorly.decomposition.non_negative_tucker_hals` với rank giới hạn `min(lc, dk*dl-1)`.

- [ ] **Step 4: Chạy, xác nhận pass** — PASS 2.

- [ ] **Step 5: Commit** — `git commit -m "feat(dtracker): nonnegative trend factors with ALS updates"`

---

### Task 7: Mùa vụ có xử lý dữ liệu ngắn

**Files:**
- Create: `dtracker/seasonal.py`
- Test: `tests/dtracker/test_seasonal.py`

**Interfaces:**
- Produces: `stl_decompose(X, period) -> (trend, seasonal, resid)`; `fit_seasonal(Xs, ds, *, period=52) -> SeasonalState(Stime, Skey, Sloc)`; `effective_ds(T, ds, period) -> int` trả `0` nếu `T < period`.

- [ ] **Step 1: Viết test**

```python
# tests/dtracker/test_seasonal.py
import numpy as np
from dtracker.seasonal import stl_decompose, effective_ds, reconstruct_seasonal

def test_effective_ds_zero_when_short():
    assert effective_ds(T=26, ds=1, period=52) == 0
    assert effective_ds(T=120, ds=1, period=52) == 1

def test_stl_recovers_sine():
    t = np.arange(200)
    X = np.zeros((200, 1, 1)); X[:, 0, 0] = np.sin(2 * np.pi * t / 52)
    _, seasonal, _ = stl_decompose(X, 52)
    assert abs(seasonal[:, 0, 0].max() - 1.0) < 0.15
    assert abs(seasonal[:, 0, 0].min() + 1.0) < 0.15

def test_reconstruct_shape():
    st = type("S", (), {"Stime": np.ones((26, 1)), "Skey": np.ones((2, 1)), "Sloc": np.ones((3, 1))})()
    assert reconstruct_seasonal(st).shape == (26, 2, 3)
```

- [ ] **Step 2: Chạy, xác nhận fail** — FAIL import.

- [ ] **Step 3: Cài** — STL per cell với `robust=True`; PARAFAC quét phẳng (flatten T,K,L) nếu `TensorLy` không cài được trên Python 3.11 trong container — chọn numpy SVD-based PARAFAC để không thêm dependency.

- [ ] **Step 4: Chạy, xác nhận pass** — PASS 3.

- [ ] **Step 5: Commit** — `git commit -m "feat(dtracker): seasonal decomposition with short-series guard"`

---

### Task 8: Outlier thưa theo MDL

**Files:**
- Create: `dtracker/outlier.py`
- Test: `tests/dtracker/test_outlier.py`

**Interfaces:**
- Produces: `sparsify(Xc, Xds, *, max_outliers=50) -> np.ndarray` — lặp chọn residual lớn nhất, dừng khi giảm `costE` nhỏ hơn `cost_unit = log T + log K + log L + 32` hoặc đạt `max_outliers`.

- [ ] **Step 1: Viết test**

```python
# tests/dtracker/test_outlier.py
import numpy as np
from dtracker.outlier import sparsify

def test_single_spike_detected():
    rng = np.random.default_rng(0)
    Xc = rng.random((20, 3, 3)) * 0.2
    Xds = Xc.copy(); Xc[7, 1, 2] = 0.95
    Xo = sparsify(Xc, Xds)
    assert np.count_nonzero(Xo) == 1
    assert Xo[7, 1, 2] > 0.5

def test_no_spike_gives_no_outlier_on_flat_data():
    Xc = np.full((10, 2, 2), 0.5); assert np.count_nonzero(sparsify(Xc, Xc)) == 0

def test_respects_max_outliers():
    Xc = np.random.default_rng(1).random((10, 3, 3)).pow(3)
    Xo = sparsify(Xc, np.zeros_like(Xc), max_outliers=3)
    assert np.count_nonzero(Xo) <= 3
```

- [ ] **Step 2: Chạy, xác nhận fail** — FAIL import.

- [ ] **Step 3: Cài** theo code gốc (`sparse`), thêm `max_outliers`.

- [ ] **Step 4: Chạy, xác nhận pass** — PASS 3.

- [ ] **Step 5: Commit** — `git commit -m "feat(dtracker): MDL-based sparse outlier extraction"`

---

### Task 9: Model (ALS vòng ngoài) và chế độ streaming

**Files:**
- Create: `dtracker/model.py`, `dtracker/stream.py`
- Test: `tests/dtracker/test_model.py`, `tests/dtracker/test_stream.py`

**Interfaces:**
- Produces: `DTrackerModel.fit(Xc, *, dk, dl, ds, seasonal_period=52, seed=0, max_iter=20, tol=1e-4)`; `forecast(h)`, `reconstruct()`, `components()`, `diffusion()` → `(dl,dl)`, `growth()` → `(dk,dl)`, `mdl_cost()`. `run_stream(X, *, lc, lf, step, dk, dl, ds, seed, dates) -> Iterator[StepRecord]`.

- [ ] **Step 1: Viết test**

```python
# tests/dtracker/test_model.py
import numpy as np
from dtracker.model import DTrackerModel

def _synthetic(T=30, K=2, L=2, seed=0):
    rng = np.random.default_rng(seed)
    t = np.arange(T)[:, None, None]
    base = 0.3 + 0.1 * np.sin(2 * np.pi * t / 26)
    return np.clip(base + rng.normal(0, 0.01, (T, K, L)), 0, 1)

def test_fit_and_shapes():
    X = _synthetic()
    m = DTrackerModel.fit(X, dk=1, dl=1, ds=0)
    assert m.reconstruct().shape == X.shape
    assert m.forecast(4).shape == (4, 2, 2)
    assert m.diffusion().shape == (1, 1)

def test_deterministic_with_seed():
    X = _synthetic()
    a = DTrackerModel.fit(X, dk=1, dl=1, ds=0, seed=7).forecast(2)
    b = DTrackerModel.fit(X, dk=1, dl=1, ds=0, seed=7).forecast(2)
    assert np.array_equal(a, b)

def test_components_sum_to_reconstruction():
    X = _synthetic()
    m = DTrackerModel.fit(X, dk=1, dl=1, ds=0)
    c = m.components()
    assert np.allclose(c["trend"] + c["seasonal"] + c["outlier"], m.reconstruct(), atol=1e-6)
```

```python
# tests/dtracker/test_stream.py
import numpy as np
from dtracker.stream import run_stream

def test_stream_emits_records():
    X = np.random.default_rng(0).random((40, 2, 2))
    dates = [f"2026-{(i % 12) + 1:02d}-01" for i in range(40)]
    recs = list(run_stream(X, lc=20, lf=4, step=4, dk=1, dl=1, ds=0, seed=0, dates=dates))
    assert len(recs) >= 2
    for r in recs:
        assert r.window.shape[0] == 20
        assert r.forecast.shape == (4, 2, 2)
        assert r.simulated is True

def test_actual_available_marks_past_weeks():
    X = np.random.default_rng(1).random((30, 1, 1))
    dates = [f"2026-01-{i + 1:02d}" for i in range(30)]
    recs = list(run_stream(X, lc=20, lf=4, step=2, dk=1, dl=1, ds=0, seed=0, dates=dates))
    assert recs[0].actual_available.shape == (4, 1, 1)
    assert recs[0].actual_available.any()
    assert not recs[-1].actual_available.all()
```

- [ ] **Step 2: Chạy, xác nhận fail** — FAIL import.

- [ ] **Step 3: Cài** — vòng ALS theo thứ tự code gốc: cập nhật RD → `Wcore` → `Wkey`/`Wloc` → seasonal → outlier; dừng khi thay đổi RMSE < `tol`. `run_stream` duyệt `t = lc, lc+step, ...`, mỗi bước: fit trên `X[t-lc:t]`, `forecast(lf)`, `actual_available` = `True` cho các tuần `s` mà `t+s < len(X)`.

- [ ] **Step 4: Chạy, xác nhận pass** — PASS 5 (tổng cả hai file), < 60s.

- [ ] **Step 5: Commit** — `git commit -m "feat(dtracker): ALS model and sliding-window stream"`

---

### Task 10: Chuyển regime

**Files:**
- Create: `dtracker/regime.py`
- Test: `tests/dtracker/test_regime.py`

**Interfaces:**
- Produces: `should_switch(keep_cost: float, switch_cost: float) -> bool`; `decide(model, Xc, modelDB, lf) -> RegimeDecision(switch: bool, keep_cost, switch_cost, new_model)`. Tích hợp vào `run_stream` (Task 9): khi `switch=True`, ghi `regime_switched=True` và thay model.

- [ ] **Step 1: Viết test**

```python
# tests/dtracker/test_regime.py
import numpy as np
from dtracker.regime import should_switch
from dtracker.stream import run_stream

def test_should_switch():
    assert should_switch(keep_cost=100.0, switch_cost=90.0) is True
    assert should_switch(keep_cost=90.0, switch_cost=90.0) is False

def test_no_switch_on_stationary_data():
    t = np.arange(60)[:, None, None]
    X = np.clip(0.5 + 0.05 * np.sin(2 * np.pi * t / 13), 0, 1) * np.ones((60, 2, 2))
    dates = [f"2026-01-{i % 28 + 1:02d}" for i in range(60)]
    recs = list(run_stream(X, lc=20, lf=4, step=4, dk=1, dl=1, ds=0, seed=0, dates=dates))
    assert not any(r.regime_switched for r in recs[1:])

def test_switch_detected_on_abrupt_change():
    t = np.arange(80)[:, None, None]
    amp = np.where(t[:, 0, 0] < 40, 0.1, 0.9)[:, None, None]
    X = np.clip(0.5 + amp * np.sin(2 * np.pi * t / 13), 0, 1) * np.ones((80, 2, 2))
    dates = [f"2026-01-{i % 28 + 1:02d}" for i in range(80)]
    recs = list(run_stream(X, lc=20, lf=4, step=2, dk=1, dl=1, ds=0, seed=0, dates=dates))
    assert any(r.regime_switched for r in recs)
```

- [ ] **Step 2: Chạy, xác nhận fail** — FAIL import.

- [ ] **Step 3: Cài** — chi phí giữ model = `costDB(modelDB) + costM(current) + costE(past, reconstruct)`; chi phí switch = thêm `costM(new_model)`. Ngưỡng cố định `> 0`.

- [ ] **Step 4: Chạy, xác nhận pass** — PASS 3. Nếu `test_switch_detected_on_abrupt_change` không qua: kiểm lại `dk=1` có đủ biểu diễn amplitude khác không; nếu không, nâng lên `dk=2` trong *test* và ghi chú vào test — không được làm yếu assertion thành `any(...) or True`.

- [ ] **Step 5: Commit** — `git commit -m "feat(dtracker): MDL regime switching"`

---

### Task 11: Public API và JSON serialization

**Files:**
- Create: `dtracker/api.py`
- Test: `tests/dtracker/test_api.py`

**Interfaces:**
- Produces: `to_jsonable(step, index: int) -> dict` (numpy → list, `simulated: True`, `index`); `precompute(td: TensorData, out_path: Path, *, lc, lf, step, dk, dl, ds, seed)` ghi `steps.jsonl` atomic.

- [ ] **Step 1: Viết test**

```python
# tests/dtracker/test_api.py
import json, numpy as np
from pathlib import Path
from dtracker.api import to_jsonable, precompute
from scripts.check_schema import validate_line, load_schema

def test_to_jsonable_conforms_to_schema():
    X = np.random.default_rng(0).random((40, 2, 2))
    dates = [f"2026-{i % 12 + 1:02d}-01" for i in range(40)]
    from dtracker.stream import run_stream
    rec = next(run_stream(X, lc=20, lf=4, step=4, dk=1, dl=1, ds=0, seed=0, dates=dates))
    d = to_jsonable(rec, index=0)
    json.dumps(d)
    assert validate_line(d, load_schema()) == []

def test_precompute_is_atomic(tmp_path):
    from dtracker.tensor import TensorData
    import numpy as np
    out = tmp_path / "steps.jsonl"
    dates = [f"2026-{i % 12 + 1:02d}-01" for i in range(40)]
    td = TensorData(data=np.random.default_rng(0).random((40, 2, 2)),
                    dates=dates, keywords=["k1", "k2"], geos=["g1", "g2"])
    precompute(td, out, lc=20, lf=4, step=4, dk=1, dl=1, ds=0, seed=0)
    assert out.exists()
    assert not list(tmp_path.glob("*.tmp"))
```

- [ ] **Step 2: Chạy, xác nhận fail** — FAIL import.

- [ ] **Step 3: Cài** — `tempfile.NamedTemporaryFile(dir=out.parent)` rồi `os.replace`; `to_jsonable` chuyển mọi `np.ndarray` về list lồng, round 6 chữ số để ổn định.

- [ ] **Step 4: Chạy, xác nhận pass** — PASS 2.

- [ ] **Step 5: Commit** — `git commit -m "feat(dtracker): public API, JSON serialisation, atomic precompute"`

---

### Task 12: Fetch Google Trends + validator public

**Files:**
- Create: `demos/common/fetch.py`, `demos/common/validate.py`, `demos/gta6/config.toml`, `demos/truong-giang/config.toml`
- Test: `tests/demos/test_validate.py`, `tests/demos/test_fetch_merge.py`

**Interfaces:**
- Produces: `fetch(config_path) -> Path`; `validate_processed(path, config_path=None) -> ValidationReport(ok, errors: list[str])`. Ghi `.meta.md` với `sha256` của từng file thô.

- [ ] **Step 1: Viết test**

```python
# tests/demos/test_validate.py
from pathlib import Path
from demos.common.validate import validate_processed

def _good(tmp_path):
    rows = ["date,volume,query,geo"]
    for d in ["2026-01-04", "2026-01-11"]:
        for q in ["a", "b"]:
            for g in ["US", "VN"]:
                rows.append(f"{d},10,{q},{g}")
    p = tmp_path / "ok.csv"; p.write_text("\n".join(rows) + "\n")
    return p

def test_valid_file(tmp_path):
    assert validate_processed(_good(tmp_path)).ok

def test_missing_cell(tmp_path):
    p = tmp_path / "bad.csv"
    p.write_text("date,volume,query,geo\n2026-01-04,1,a,US\n")
    r = validate_processed(p)
    assert not r.ok and any("missing" in e for e in r.errors)

def test_out_of_range_volume(tmp_path):
    p = _good(tmp_path); p.write_text(p.read_text().replace("10,a,US", "150,a,US", 1))
    assert not validate_processed(p).ok
```

```python
# tests/demos/test_fetch_merge.py
import numpy as np
from demos.common.fetch import merge_with_anchor

def test_anchor_maps_batches_to_same_scale():
    anchor = np.array([10.0, 50.0, 100.0])
    batch_anchor = np.array([5.0, 25.0, 50.0])   # cùng xu hướng, nửa thang
    other = np.array([2.0, 10.0, 20.0])
    merged = merge_with_anchor(anchor, batch_anchor, other)
    import numpy as np
    assert np.allclose(merged, np.array([4.0, 20.0, 40.0]), atol=1e-6)
```

- [ ] **Step 2: Chạy, xác nhận fail** — FAIL import.

- [ ] **Step 3: Cài** — `merge_with_anchor(anchor_ref, anchor_batch, values) -> np.ndarray` dùng tỉ lệ tuyến tính qua `np.polyfit` bậc 1; `fetch` dùng `pytrends` với `GoogleTrends` params `gprop=""` (Search web, loại News/Images/YouTube), lô ≤5, retry có backoff; mỗi lô ghi `data/raw/<ds>/batch_<n>.csv` và `.json` chứa metadata truy vấn; `.meta.md` chứa `sha256` từng file thô.

- [ ] **Step 4: Chạy, xác nhận pass** — PASS 4.

- [ ] **Step 5: Commit** — `git commit -m "feat(demos): Google Trends fetch with anchor merge and public validator"`

---

### Task 13: Dữ liệu thật cho hai demo

**Files:**
- **Files:**
- Create: `data/processed/gta6.csv.gz`, `data/processed/gta6.meta.md`, `data/processed/truong_giang.csv.gz`, `data/processed/truong_giang.meta.md`, `tests/fixtures/demo_small/input.csv.gz`
- Modify: `.gitignore` (cho phép commit các file này)

**Interfaces:**
- Consumes: `fetch`, `validate_processed`.

- [ ] **Step 1: Chạy fetch cho hai dataset**

Run: `python -m demos.common.fetch --config demos/gta6/config.toml` và `--config demos/truong-giang/config.toml`
Expected: `data/processed/*.csv.gz` + `.meta.md` xuất hiện, mỗi file có mục `sha256` cho từng file thô.

- [ ] **Step 2: Validate**

Run: `python -c "from demos.common.validate import validate_processed; import sys; r=validate_processed('data/processed/gta6.csv.gz'); print(r.errors); sys.exit(not r.ok)"`
Expected: `[]`, exit 0. Lặp lại cho `truong_giang`.

- [ ] **Step 3: Nếu bị chặn** — sửa `fetch` để chạy với file thô tải tay đặt sẵn trong `data/raw/<ds>/`, ghi vào `.meta.md` dòng `manual_download: true` và lý do. Không được tạo file processed giả.

- [ ] **Step 4: Tạo fixture CI** — `tests/fixtures/demo_small/input.csv.gz` (chuỗi 40 tuần, 2 khóa × 2 geo, tay tạo, commit), dùng ở Task 14 test.

- [ ] **Step 5: Commit**

```bash
git add data/processed/gta6.csv.gz data/processed/gta6.meta.md data/processed/truong_giang.csv.gz data/processed/truong_giang.meta.md tests/fixtures/demo_small/input.csv.gz .gitignore
git commit -m "data: processed gta6 and truong_giang (6 months, search filter), CI fixture"
```

---

### Task 14: Precompute CLI + dataset config

**Files:**
- Create: `scripts/precompute.py`, `configs/datasets.toml`
- Test: `tests/test_precompute_cli.py`

**Interfaces:**
- Produces: `python -m scripts.precompute --dataset gta6 --out /state`; đọc `configs/datasets.toml` để lấy `lc/lf/step/dk/dl/ds/seed` cho từng dataset; ghi `/state/<ds>/steps.jsonl` và `/state/<ds>/meta.json`.

- [ ] **Step 1: Viết test**

```python
# tests/test_precompute_cli.py
import json, subprocess, sys
from pathlib import Path

def test_cli_writes_steps_and_meta(tmp_path):
    out = tmp_path / "state"
    r = subprocess.run([sys.executable, "-m", "scripts.precompute",
                        "--dataset", "fixture", "--out", str(out),
                        "--input", "tests/fixtures/demo_small/input.csv.gz"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert (out / "fixture" / "steps.jsonl").exists()
    meta = json.loads((out / "fixture" / "meta.json").read_text())
    assert meta["lc"] == 26 and meta["simulated"] is True
```

- [ ] **Step 2: Chạy, xác nhận fail** — FAIL.

- [ ] **Step 3: Cài** — CLI đọc config, gọi `load_processed`, `run_stream`, `to_jsonable`; `meta.json` chứa `keywords`, `geos`, `start`, `end`, `lc`, `lf`, `step`, `simulated: True`, `source: "Google Trends — web search (News excluded)"`.

- [ ] **Step 4: Chạy, xác nhận pass** — PASS 1.

- [ ] **Step 5: Commit** — `git commit -m "feat: precompute CLI and dataset configs"`

---

### Task 15: API FastAPI + SSE

**Files:**
- Create: `web/api/main.py`, `web/api/storage.py`, `web/api/requirements.txt`
- Test: `tests/api/test_api.py`

**Interfaces:**
- Consumes: `steps.jsonl`, `meta.json`, schema.
- Produces: các endpoint ở spec §8. `IterableResponse` từ `starlette.responses.StreamingResponse`.

- [ ] **Step 1: Viết test**

```python
# tests/api/test_api.py
import json
from fastapi.testclient import TestClient
from web.api.main import create_app

def _app(tmp_path):
    state = tmp_path / "state" / "fixture"; state.mkdir(parents=True)
    (state / "steps.jsonl").write_text("\n".join(
        open("tests/fixtures/demo_small/steps.jsonl").read().splitlines()))
    (state / "meta.json").write_text(json.dumps({"lc": 26, "lf": 4, "simulated": True}))
    return create_app(state_root=tmp_path / "state")

def test_health(tmp_path):
    r = TestClient(_app(tmp_path)).get("/api/health")
    assert r.status_code == 200 and r.json()["datasets_ready"] == ["fixture"]

def test_missing_dataset_is_503(tmp_path):
    r = TestClient(_app(tmp_path)).get("/api/datasets/nope/stream")
    assert r.status_code == 503

def test_stream_emits_simulated_frames(tmp_path):
    client = TestClient(_app(tmp_path))
    with client.stream("GET", "/api/datasets/fixture/stream?interval_ms=0") as resp:
        lines = [l for l in resp.iter_lines() if l.startswith("data:")]
    payloads = [json.loads(l[5:]) for l in lines]
    assert len(payloads) >= 3
    assert all(p["simulated"] is True for p in payloads)

def test_last_event_id_resumes(tmp_path):
    client = TestClient(_app(tmp_path))
    with client.stream("GET", "/api/datasets/fixture/stream?interval_ms=0",
                       headers={"Last-Event-ID": "1"}) as resp:
        ids = [l for l in resp.iter_lines() if l.startswith("id:")]
    assert ids[0] == "id: 2"
```

- [ ] **Step 2: Chạy, xác nhận fail** — FAIL.

- [ ] **Step 3: Cài** — đọc `steps.jsonl` một lần khi request, validate bằng schema, phát theo `interval_ms`, `from` và `Last-Event-ID`, `event: regime` sau bước có switch, `event: done` cuối.

- [ ] **Step 4: Chạy, xác nhận pass** — PASS 4.

- [ ] **Step 5: Commit** — `git commit -m "feat(api): FastAPI with SSE replay and resume"`

---

### Task 16: Docker

**Files:**
- Create: `Dockerfile.api`, `Dockerfile.web`, `docker-compose.yml`, `.env.example`, `scripts/smoke.sh`, `web/nginx.conf`

**Interfaces:**
- Consumes: Task 14, 15.
- Produces: `docker compose up --wait` → `localhost:3000` render được; `scripts/smoke.sh` exit 0.

- [ ] **Step 1: Viết `scripts/smoke.sh`** — curl `/api/health` (chờ ≤120s, poll), mở `/api/datasets/gta6/stream?interval_ms=0` bằng `curl -N --max-time 10` và assert ≥3 dòng `data:`, kiểm `"simulated": true`.

- [ ] **Step 2: Tạo Dockerfile/compose** — `precompute` service chạy Task 14 CLI vào volume `dtracker_state`; `api` `depends_on: precompute: service_completed_successfully`; `web` nginx proxy `/api` → `api:8000`.

- [ ] **Step 3: Chạy**

Run: `docker compose up -d --wait && ./scripts/smoke.sh && docker compose down`
Expected: exit 0, smoke in "OK: 3+ frames, simulated".

- [ ] **Step 4: Commit** — `git commit -m "build: docker compose for api, precompute and web"`

---

### Task 17: Frontend (sub-agent, worktree riêng)

**Files (trong worktree của sub-agent):** `web/frontend/**`

**Interfaces:**
- Consumes: schema + fixture + spec §8.

- [ ] **Step 1:** Spawn sub-agent `kimi k3.1 pro` với worktree riêng; giao spec §8, `schemas/step_record.schema.json`, `tests/fixtures/demo_small/steps.jsonl`.
- [ ] **Step 2:** Sub-agent dựng React+Vite+TS, dùng fixture qua `VITE_FIXTURE_MODE=1` khi không có API.
- [ ] **Step 3:** Vitest: (a) hook SSE parse đúng frame `event/id/data`; (b) `regime_switched` hiện badge; (c) nhãn "REPLAY (mô phỏng)" luôn render; (d) fixture mode render 3 bước.
- [ ] **Step 4:** Merge vào nhánh chính, `Dockerfile.web` build lại → smoke chạy lại trong CI.
- [ ] **Step 5:** Commit trong nhánh frontend, merge.

---

### Task 18: CI/CD

**Files:**
- Create: `.github/workflows/ci.yml`, `.github/workflows/deploy.yml`

**Interfaces:**
- Consumes: tất cả task trên.

- [ ] **Step 1: Viết `ci.yml`** với 5 job: `lint`, `test` (pytest + `check_schema` trên fixtures), `test-web` (Vitest), `docker` (`compose build` + `up --wait --build` với fixture nhỏ + `smoke.sh`), `schema-check` (`python -m scripts.check_schema --all`).
- [ ] **Step 2: Bật required checks** trên `main` — ghi vào `docs/ci.md` vì không cấu hình được bằng file trong repo; ghi các bước thao tác tay cho chủ repo.
- [ ] **Step 3: `deploy.yml`** chỉ build/push GHCR khi có tag `v*`, không tự deploy.
- [ ] **Step 4: Kiểm**

Run: `act -j test` (nếu có `act`) hoặc push nhánh thử và xem Actions xanh.
Expected: 5 job xanh.

- [ ] **Step 5: Commit** — `git commit -m "ci: lint, tests, schema contract, docker smoke, ghcr release"`

---

### Task 19: Tài liệu chạy, README gốc cập nhật

**Files:**
- Modify: `README.md` (thêm mục "Chạy demo: docker compose up"), `docs/interfaces.md` (ghi bổ sung: demo dùng `lc=26/lf=4/step=2`; precompute/replay; upload bỏ), `dtracker/README.md` (khác biệt với code gốc)

- [ ] **Step 1:** Viết mục README: `cp .env.example .env && docker compose up --build` → `http://localhost:3000`, chọn dataset; ghi rõ dữ liệu là lịch sử phát lại.
- [ ] **Step 2:** Cập nhật `docs/interfaces.md` mục 2 & 3 cho khớp thực tế đã làm.
- [ ] **Step 3:** Chạy lại `docker compose up --wait && ./scripts/smoke.sh` từ clone sạch để xác nhận lần cuối.
- [ ] **Step 4: Commit** — `git commit -m "docs: how to run demo, interface updates, implementation deltas"`

## Self-Review

- **Spec coverage:** §5 kiến trúc → Task 14/15/16; §6 `dtracker` → Task 3–11; §7 dữ liệu → Task 12–13; §8 API/SSE → Task 15; §9 Docker → Task 16; §10 CI → Task 18; §11 worktree → Task 17; §3 ràng buộc (search filter, không upload, simulated) → Task 12, 15, 19; §2 ngoài phạm vi (không RankUpdate, không reproduce) → Task 9/10 ghi rõ và §6 tài liệu.
- **Step scan:** Không còn step "handle edge cases", mỗi step có lệnh và đầu ra mong đợi. Task 12 Step 3 nêu cụ thể cách chuyển sang tải tay, không phải "xử lý lỗi".
- **Type consistency:** `StepRecord`/`to_jsonable`/`precompute`/`validate_processed`/`run_stream`/`load_processed` dùng cùng chữ ký xuyên suốt. `fit_seasonal` trả `SeasonalState` thay `type("S", ...)` trong test — implementation dùng `dataclass` cùng tên field.
- **Review Focus:** dataset ngắn → Task 7 (`effective_ds`, test mùa vụ trên dữ liệu ngắn); geo toàn 0 → Task 12 validator; thiếu tuần giữa chừng → Task 3 `missing cells` + Task 12; file dở → Task 11 `test_precompute_is_atomic`; SSE reconnect → Task 15 `test_last_event_id_resumes`.
- **Proportion:** 19 task bao toàn bộ repo demo; chi tiết chỉ ở chỗ cần quyết định (chữ ký, giá trị cụ thể), phần thân hàm để người thực hiện.

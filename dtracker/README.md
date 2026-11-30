# `dtracker/` – Bản tự cài đặt D-Tracker

**Phụ trách:** #3 Reproduce 1 (mô hình lõi), #4 Reproduce 2 (streaming)

Khu vực này chứa **bản cài đặt lại D-Tracker do nhóm tự viết**, theo mô tả trong paper. Không copy code gốc; được đọc code gốc để đối chiếu.

## Mục tiêu

Cài đặt đủ các thành phần của mô hình, cung cấp đúng các chức năng ghi trong `docs/interfaces.md` mục 3, để `experiments/` và `demos/` dùng được.

## Phân chia bên trong

| Phần | Người | Nội dung |
|---|---|---|
| Trend | #3 | Phân rã tensor với lõi động học sinh ra từ hệ phản ứng–khuếch tán (tốc độ tăng trưởng, cường độ khuếch tán giữa các nhóm địa điểm) |
| Seasonal | #3 | Thành phần mùa vụ theo chu kỳ (mặc định 52 tuần) |
| Outlier | #3 | Thành phần bất thường thưa (sparse) |
| Ước lượng tham số | #3 | Vòng lặp ALS cập nhật lần lượt từng thành phần |
| Streaming | #4 | Cập nhật mô hình khi có dữ liệu tuần mới, chi phí không tăng theo độ dài chuỗi |
| Chọn số chiều và regime | #4 | Chọn số nhóm từ khóa/địa điểm bằng chi phí MDL, phát hiện điểm thay đổi, lưu và chuyển regime |

#3 và #4 chia file sao cho mỗi người sửa file riêng, chỉ dùng chung phần khai báo API.

## Việc cần làm

- [ ] #3 điền mục 2–4 trong `docs/paper_notes.md` (ký hiệu, mô hình, ALS)
- [ ] #4 điền mục 5 trong `docs/paper_notes.md` (streaming, MDL, regime)
- [ ] Đề xuất tên hàm cụ thể cho API, ghi vào `docs/interfaces.md` mục 3 (PR riêng)
- [ ] Cài đặt trend + seasonal + outlier + ALS, fit được trên một dataset của paper
- [ ] Cài đặt streaming và regime switching
- [ ] Kiểm tra trên dữ liệu giả có lời giải biết trước (xem `tests/`)

## Đầu ra

- Mô hình chạy được trên ít nhất một dataset của paper và trên dữ liệu demo.
- Một đoạn mô tả ngắn những chỗ **bản tự cài đặt khác code gốc** (để đưa vào report và slides).

---

## Bản cài đặt hiện tại (nhánh `feat/dtracker-airquality-demo`)

Gói Python thuần (numpy + scipy), không phụ thuộc `tensorly`, `lmfit` hay `statsmodels`.

| File | Paper | Nội dung |
|---|---|---|
| `ode.py` | Eq. 3 | Hệ phản ứng–khuếch tán `dw_ij/dt = a_ij w_ij + Σ_j' d_ijj' max(0, w_ij' − w_ij)`, tích phân RK4, chạy theo lô (batched) |
| `tensor_ops.py` | Eq. 2, 4, 6–8 | Tái tạo Tucker/CP, phân rã cổ điển (thay STL), CP-ALS, NTD và luật nhân cho W_key/W_loc |
| `mdl.py` | Eq. 10 | `log*`, chi phí tham số (32 bit/số khác 0), chi phí dữ liệu Gauss, làm thưa outlier theo MDL |
| `model.py` | Alg. 2 | `estimate()`: khởi tạo rồi lặp ALS gồm θ (LM có biên), W (luật nhân), mùa vụ (ALS), outlier (MDL) |
| `stream.py` | Alg. 1, 3, 4 | `DTrackerStream`: giữ hay chuyển regime theo MDL, RankUpdate ±1, dự báo `lf` bước, có thể resume khi thêm dữ liệu |

```python
from dtracker import DTrackerStream, StreamConfig
st = DTrackerStream(StreamConfig(lc=84, lf=14, period=7, dt=7)).extend(X)   # X: (T, K, L) đã chuẩn hóa
st.steps[-1].forecast        # (lf, K, L)
st.regimes                   # danh sách regime và tham số
```

### Khác biệt so với paper và code gốc

1. **ODE**: RK4 bước cố định (2 bước con mỗi đơn vị thời gian) thay cho `odeint`. Khuếch tán chỉ chảy từ nơi cao xuống nơi thấp (`max(0, ·)`), giống code gốc; paper viết `(w_ij' − w_ij)`.
2. **Bước θ**: `scipy.optimize.least_squares` (trust-region có biên, cùng họ với LM) trên phần dư **rút gọn tương đương**. Với W cố định, ‖X − G×W‖² = ‖L_kᵀ(G − G*)L_l‖² + hằng số, trong đó G* là lõi bình phương tối thiểu và L là Cholesky của W Wᵀ. Jacobian tính bằng sai phân hữu hạn theo lô, chỉ tốn 1 lần mô phỏng. Biên: a ∈ [−0.3, 0.3], d ∈ [0, 1].
3. **Mùa vụ**: S_time bị ràng buộc tuần hoàn (lưu đúng một chu kỳ) và ALS chạy trên phần dư đã gấp theo pha. Dự báo lặp lại chu kỳ, giống code gốc.
4. **Khởi tạo**: phân rã trung bình trượt thay cho STL. NTD khởi tạo bằng k-means (gom nhóm gần cứng), vì khởi tạo bằng SVD cho ra các nhóm trộn lẫn nên ODE khớp kém.
5. **Chuẩn hóa scale**: sau mỗi lần cập nhật, hàng W_key được đưa về max = 1 và scale chuyển vào w0. Cách này đúng chính xác vì hệ thuần nhất theo từng lát khóa. W_loc không chuẩn hóa từng hàng được, vì khuếch tán liên kết các nhóm vùng.
7. **Thang thời gian ODE** (`StreamConfig.window_time`): code gốc tích phân trên `t = linspace(0, 1, Lc)`, tức cả cửa sổ là 1 đơn vị thời gian, với a ∈ [−2, 2], d ∈ [0, 1]. Mặc định cũ coi mỗi bước là 1 đơn vị với a ∈ [−0.3, 0.3], nên dự báo 39 bước có thể tăng tới e^11.7 và vài cửa sổ bị "nổ" (Device h=26: MAE 1.67 so với 0.90 của paper). `window_time=True` dùng giới hạn của code gốc quy về từng bước (a ≤ 2/(Lc−1), d ≤ 1/(Lc−1)); hiện bật cho dataset `disease` (Device h=26 còn 1.30). Các dataset khác giữ mặc định cũ để không phải tính lại state.
6. **Chặn dưới số nhóm**: `StreamConfig.min_dk/min_dl/min_ds`. Dataset ecommerce nhỏ (104 × 7 × 5) nên MDL thuần sẽ co về 1 nhóm. Demo phụ giữ ≥ 2 nhóm, theo cận dưới lưới khởi tạo của paper.

Kiểm thử: `pytest tests/dtracker`, trên dữ liệu tổng hợp có lời giải biết trước. Các test kiểm tra: khôi phục nhóm từ khóa/địa điểm, dự báo tốt hơn ít nhất 3 lần so với cách giữ nguyên giá trị cuối, phát hiện đổi regime, giữ được spike làm outlier, và serialise/khôi phục.

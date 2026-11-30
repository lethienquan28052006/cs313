# Quy trình reproduce D-Tracker (Table 3)

Mục tiêu là chạy lại code gốc của tác giả (https://github.com/Higashiguchi-Shingo/D-Tracker) để so MAE/RMSE với Table 3 của paper (KDD 2025, arXiv 2505.00242).

---

## 1. Các bước đã làm

1. **Chuẩn bị môi trường:** tạo venv riêng (Python 3.13, NumPy, TensorLy, ...), chỉ chạy trên CPU và không dùng GPU. Mỗi job chạy với `nice -n 19` và 1 luồng (`OMP_NUM_THREADS=1`).
2. **Tải code gốc:** clone repo D-Tracker và **không sửa dòng code nào**. Mỗi biến thể (init=1, Covid) chạy trong một bản copy riêng để kết quả không ghi đè lên nhau.
3. **Dữ liệu:** dùng file `.csv.gz` có sẵn trong repo.
   - GoogleTrends gồm 5 bộ Device, Pythonlib, VoD, Chatapp và Language, từ 2010 đến 2022, theo tuần.
   - Covid-19 theo ngày.
   - Hàm `load_tensor` của tác giả đọc dữ liệu thành tensor (thời gian × từ khóa × quốc gia) và chuẩn hóa min–max về [0, 1].
4. **Chạy D-Tracker:**
   - GoogleTrends chạy bằng script của tác giả, `bin/run.sh <dataset>` (gọi qua `run_one.sh`).
   - Covid-19 chạy bằng `run_covid.sh`, vì repo không có script cho Covid.
5. **Tính sai số:** `accuracy.py` của tác giả tính MAE và RMSE cho 3 tầm dự báo.
   - GoogleTrends: 13, 26 và 39 tuần.
   - Covid-19: 7, 14 và 21 ngày.
6. **So sánh với paper:** `parse_results.py` gom kết quả thành bảng (đơn vị ×10⁻²) rồi đặt cạnh số của paper.
7. **Thử thêm init=1:** chạy lại toàn bộ với `--init 1` để kiểm tra giả thuyết rằng paper dùng init=1.

---

## 2. Hyperparameter đã dùng / đã chỉnh

**GoogleTrends:** giữ nguyên `bin/run.sh` của tác giả. Thay đổi duy nhất là chạy thêm một lần với `init = 1`.

| Tham số | Giá trị | Có chỉnh không? |
|---|---|---|
| lc (cửa sổ nhìn lại) | 104 tuần | không, giống run.sh |
| lf (dự báo xa nhất) | 39 tuần | không |
| init | **0** (run.sh) và **1** (chạy thêm) | **có, thêm init=1** |
| rankupdate | 1 | không |
| outlier | 1 | không |
| stl | 0 | không |
| maxdk / maxdl / maxds | 4 / 4 / 2 | không (mặc định trong main.py) |
| seasonal_period | 52 | không |
| start / end timestep (đoạn tính sai số) | 312 / 636 | không |

**Covid-19:** repo không có script cho Covid nên nhóm tự đặt các tham số sau theo paper.

| Tham số | Giá trị | Lý do |
|---|---|---|
| lc | **56 ngày** | paper ghi Covid dùng lc = 56 |
| lf | **21 ngày** (đánh giá ở 7/14/21) | theo Table 3 |
| ngày dữ liệu | 2020-01-01 → 2022-09-30 | khoảng thời gian của bộ dữ liệu |
| seasonal_period | **52** (chính), thử thêm **7** | 52 là mặc định của code; 7 = chu kỳ tuần, hợp với dữ liệu theo ngày |
| start / end timestep | **400 / 968** | 400 là mốc đầu tiên từ 01/02/2021 (paper train năm 2020 và validate tháng 1/2021) |
| init | 0 (chính), thử thêm 1 | như GoogleTrends |
| rankupdate / outlier / stl | 1 / 1 / 0 | như GoogleTrends |

---

## 3. init = 0 và init = 1 khác nhau thế nào?

D-Tracker cần biết trước 3 con số kích thước:
- **dk**: số "đường quan tâm ẩn" (chủ đề)
- **dl**: số nhóm quốc gia
- **ds**: số mẫu mùa vụ

Tham số `init` quyết định cách chọn 3 con số này **lúc bắt đầu**:

| | init = 0 | init = 1 |
|---|---|---|
| Cách chọn | dùng luôn giá trị cố định **(dk, dl, ds) = (3, 2, 1)** | **thử mọi tổ hợp** dk 2–4, dl 2–4, ds 0–2 và chọn tổ hợp có chi phí MDL nhỏ nhất (mô tả dữ liệu tốn ít bit nhất) |
| Ai dùng | script `run.sh` của tác giả | phần mô tả phương pháp trong paper |
| Tốc độ | nhanh hơn | chậm hơn vì phải thử 27 tổ hợp lúc đầu |
| Kích thước chọn được | luôn (3, 2, 1) | Pythonlib (2,2,0), Language (4,4,0), VoD (2,3,2), Device (2,3,2), Chatapp (4,3,2) |

Code nằm ở `src/dtracker.py`, dòng 517–530.

**Lưu ý:** init chỉ ảnh hưởng **điểm xuất phát**. Sau đó, vì `rankupdate = 1`, model vẫn tự thêm hoặc bớt kích thước khi dữ liệu thay đổi. Dù vậy, điểm xuất phát khác nhau vẫn làm kết quả của cả quá trình khác nhau.

**Kết quả so với paper:**
- init=0 gần paper hơn ở đa số dataset: 11/18 ô MAE lệch ≤ 0.05 so với paper.
- init=1 khớp gần như chính xác ở Pythonlib nhưng lệch xa hơn ở Device.
- Kết luận: không có một setting nào khớp paper ở mọi dataset. Bảng chính dùng init=0 vì đó là script tác giả công bố.

---

## 4. Thời gian chạy (init = 0)

- Trung bình 12.5 giây cho mỗi bước (6–28 giây tùy dataset).
- Mỗi bộ GoogleTrends có 134 bước; Covid-19 có 229 bước.
- Mỗi dataset mất 14–62 phút. Tổng cộng khoảng 3.1 giờ. init=1 chạy lâu hơn, tổng khoảng 4.9 giờ.

---

## 5. File liên quan

- `run_one.sh`: chạy `run.sh` của tác giả (init=0)
- `run_variant.sh`: chạy giống run.sh nhưng với init=1
- `run_covid.sh`: chạy Covid-19
- `parse_results.py`: gom kết quả và so với paper
- `results/table3.md`: bảng kết quả cuối
- `results/hyperparameters.md`: hyperparameter của tất cả các model, kể cả baseline

# Hợp đồng dữ liệu và API (chốt ngày đầu)

File này để nhóm reproduce (#3, #4) và nhóm demo (#5, #6) làm song song mà không phải chờ nhau. **Muốn đổi bất kỳ mục nào thì mở PR riêng và cần cả hai nhóm đồng ý** (xem `CONTRIBUTING.md`).

## 1. Định dạng dữ liệu

Dùng **đúng định dạng của code gốc**, để dữ liệu demo chạy được cả bằng code gốc lẫn bản tự cài đặt.

### File CSV dạng "long"

| Cột | Kiểu | Ý nghĩa |
|---|---|---|
| `date` | `YYYY-MM-DD` | ngày đầu tuần (dữ liệu theo tuần) |
| `volume` | số thực | mức quan tâm Google Trends (0–100 sau khi ghép thang đo) |
| `query` | chuỗi | từ khóa |
| `geo` | chuỗi | mã địa điểm: mã quốc gia ISO alpha-2 (`US`, `VN`…) hoặc mã tỉnh (`VN-SG`…) |

Ví dụ:

```
date,volume,query,geo
2022-01-02,12.0,GTA 6,US
2022-01-02,3.5,GTA 6,VN
```

Quy ước:
- Mọi tổ hợp (date, query, geo) đều phải có một dòng; thiếu dữ liệu thì ghi `0`.
- File nén `.csv.gz`, đặt tên `<dataset>.csv.gz` (ví dụ `gta6.csv.gz`, `truong_giang.csv.gz`).
- Mỗi dataset có thêm một file mô tả `<dataset>.meta.md`: danh sách từ khóa, địa điểm, khoảng thời gian, từ khóa neo, ngày tải.

### Tensor

- Từ CSV dựng tensor shape **(T, K, L)**: số tuần × số từ khóa × số địa điểm.
- Thứ tự từ khóa và địa điểm: **sắp xếp theo bảng chữ cái** (giống code gốc).
- Chuẩn hóa: **min-max trên toàn bộ tensor** về [0, 1] (giống code gốc, chế độ `scale="full"`).

## 2. Độ dài dữ liệu và các tham số cửa sổ

Code gốc chạy với các giá trị sau (trong `bin/run.sh`):

| Tham số | Giá trị gốc | Ý nghĩa |
|---|---|---|
| `lc` | 104 | độ dài cửa sổ hiện tại (2 năm) |
| `lf` | 39 | số tuần dự báo |
| đánh giá | 13 / 26 / 39 tuần | các tầm dự báo được tính sai số |
| `seasonal_period` | 52 | chu kỳ mùa vụ theo năm |

Dữ liệu của paper dài khoảng 17 năm (~880 tuần). Google Trends chỉ trả dữ liệu theo tuần khi khoảng thời gian không quá khoảng 5 năm (~260 tuần), nên dữ liệu demo sẽ ngắn hơn nhiều. Nhóm demo cần thử và ghi lại giá trị `lc` / `lf` đã dùng.

## 3. API mô hình

Bản tự cài đặt (`dtracker/`) và phần gọi code gốc đều phải cung cấp **cùng các chức năng** dưới đây. Nhờ vậy demo và thí nghiệm đổi qua lại giữa hai bản mà không phải sửa gì.

| Chức năng | Đầu vào | Đầu ra |
|---|---|---|
| Khởi tạo mô hình | tensor đoạn đầu (lc × K × L) | mô hình đã fit |
| Cập nhật streaming | dữ liệu tuần mới (K × L) | mô hình đã cập nhật |
| Dự báo | số tuần h | tensor (h × K × L) |
| Lấy các thành phần | — | trend, seasonal, outlier, cùng shape với dữ liệu |
| Lấy ma trận lan truyền | — | cường độ diffusion giữa các nhóm địa điểm, kèm nhóm của từng địa điểm |
| Lấy các regime | — | danh sách thời điểm chuyển regime |

Tên hàm và tham số cụ thể do #3 và #4 đề xuất trong PR đầu tiên vào `dtracker/`, rồi ghi bổ sung vào mục này.

## 3b. Ngoại lệ bổ sung cho dataset `crypto` (five-minute live)

Dataset quan sát crypto dùng cùng long CSV/tensor engine nhưng có contract riêng đã được duyệt tại `docs/superpowers/specs/2026-11-29-crypto-narrative-radar-design.md`; không thay đổi các quy ước của dataset paper ở trên.

- `query`: một trong `close_price`, `quote_volume`, `trade_count`; `geo`: một trong 15 asset IDs theo thứ tự trong `data_sources/crypto.py`. Không suy diễn `geo` thành quốc gia hoặc tọa độ thật.
- Tensor `(T,3,15)`, mỗi `T` là **cuối một khoảng 5 phút đã đóng theo UTC**. Mỗi mốc phải có đủ 45 ô số hữu hạn không âm. Missing cells/gaps là lỗi; zero do sàn trả về vẫn là dữ liệu hợp lệ.
- `lc=576`, `lf=12`, `period=288`, `dt=1`, `time_scale=12`, horizon `1/3/6/12`, mặc định `6` = 30 phút.
- Scale `max_each`: `lo=0`, `hi=max` của từng `(metric,asset)` chỉ trên 576 mốc khởi tạo và đóng băng khi resume. Giá trị mới không bị clip; có thể vượt 1. Raw units vẫn dùng khi hiển thị.
- `close_price` và `quote_volume` hiển thị USDT; `trade_count` hiển thị số lượt giao dịch, không gọi là Google Search Interest.
- `GET /api/crypto/group_series?i&loc&lookback` trả giá thật tới cutoff và giá đã đổi về mốc 100 cho các coin cùng nhóm Wloc tại step đó. `detail.network` chứa tọa độ network riêng, nullable geography vẫn null trên `map`.
- Mũi tên dùng instantaneous flux `F = D × max(0,w_nguồn-w_đích)`; không diễn giải là tiền thật hoặc khuyến nghị giao dịch.
- `CRYPTO_AUTO=1` opt-in scheduler năm phút qua FastAPI lifespan. Một job/writer duy nhất; lỗi fetch giữ snapshot/state trước, status ghi lỗi và last success thay vì đánh dấu cập nhật mới thành công. Response không đạt mốc mới nhất đã close là lỗi stale, không phải no-op thành công.
- Các writer theo CLI/server của crypto dùng cùng POSIX lock `data/processed/.locks/crypto.lock` quanh source-only/build/fetch+build tương ứng. Source/state ghi qua unique file tạm cùng thư mục. Cache API có generation để request đọc xong sau invalidate phải đọc lại, không reinsert entry cũ.
- Crypto giữ precision của raw series/step thay vì round 3 decimals để hỗ trợ asset giá nhỏ; UI dùng significant digits vừa đủ và tính MAE trên cùng các giá trị raw đó.
- Auto-follow chỉ tự chạy ở Overview/latest/detail-ready/phase 0/không playing. Crypto snapshot refresh giữ metric, coin, horizon, view và disclosure; `interactionSerial` loại bỏ metadata continuation đã cũ khi người dùng thao tác trong lúc chờ.

## 3c. Ma trận theo regime trên UI/API

`GET /api/{ds}/regime/{id}` chỉ đọc `StreamState.regimes[id].model`, không refit và không sửa state. `id=-1` chọn regime mới nhất; ID ngoài phạm vi trả 404.

Response gồm `id,start,end,ranks,A,D,key_groups,loc_groups,model_kind="active_regime"`.

- `A[i][j]` có shape `(dk,dl)`: hàng latent K_i, cột latent L_j.
- `D[i][j][j']` có shape `(dk,dl,dl)`: **nguồn j' → đích j**. Panel How chọn K_i để xem slice dl×dl.
- Người đọc thường cần mũi tên từ trái sang phải nên bảng D trên UI hiển thị **dòng=nguồn j', cột=đích j**, cell vẫn chính xác `D[i][j][j']`; diagonal luôn theo model và không được phát minh thành arrow.
- `key_groups/loc_groups` được tính từ chính `regime.model`, không lấy từ `step.window_model` của bước đang xem. Giá trị A/D trả full JSON float precision để hệ số nhỏ không giả tạo thành 0.
- Panel mặc định theo regime của step hiện tại; chọn regime khác chỉ pin bảng và không đổi forecast/step. Đổi dataset/step trả panel về chế độ follow. Mọi request mới invalidate nội dung cũ và response cũ không được ghi đè lựa chọn mới.

## 4. Đầu ra kết quả

- Bảng số liệu: CSV, cột gồm `dataset, method, horizon, metric, value`.
- Hình: PNG (cho slides) và PDF (cho report), đặt trong `figures/` của khu vực tạo ra hình.
- Tên hình: `<dataset>_<loại-hình>.png`, ví dụ `gta6_diffusion_map.png`, `device_forecast_h13.png`.

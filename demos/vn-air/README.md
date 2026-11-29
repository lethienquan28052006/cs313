# `demos/vn-air/` – Không khí Việt Nam × D-Tracker

> **Câu hỏi demo:** *Ô nhiễm không khí ở Việt Nam đi từ đâu tới đâu, theo mùa nào, và vài tuần tới sẽ ra sao?*

Demo áp dụng D-Tracker (KDD 2025) lên **dữ liệu chính thức** về chất lượng không khí của **63 tỉnh/thành Việt Nam**
(kèm tên tỉnh mới sau sáp nhập 01/07/2025), kèm **giao diện web** để trình bày trực tiếp trên lớp.

![Bản đồ nhóm tỉnh và khuếch tán](figures/vn_air_diffusion_map.png)

## 1. Vì sao chọn đề tài này

| Tiêu chí | Đáp ứng thế nào |
|---|---|
| Liên quan Việt Nam, đang được quan tâm | Bụi mịn mùa khô ở Hà Nội và miền Bắc, mùa đốt đồng/cháy rừng tháng 3–4, chênh lệch Bắc–Nam |
| Nguồn dữ liệu chính thức | **Copernicus Atmosphere Monitoring Service (CAMS)** – chương trình chính thức của EU, lấy qua Open-Meteo API (miễn phí, không cần key). **NASA FIRMS** – điểm cháy vệ tinh MODIS, dùng để kiểm chứng outlier |
| Giống dữ liệu của paper | Paper: *từ khóa × quốc gia × tuần*. Demo: **chất ô nhiễm × tỉnh × tuần**. Cùng dạng tensor (T, K, L), cùng định dạng CSV `date, volume, query, geo` (`docs/interfaces.md`) |
| Phân tích được xu hướng | Có đủ **trend** (dài hạn), **seasonal** (chu kỳ 52 tuần rất rõ), **outlier** (đợt cháy, đợt ô nhiễm bất thường), **khác biệt giữa các vùng** để D-Tracker tìm nhóm và hướng khuếch tán |
| Dữ liệu dày | Không có ô trống (khác Google Trends theo tỉnh, nơi tỉnh nhỏ gần như toàn 0) |

**Ánh xạ paper → demo**

| Paper (GoogleTrends) | Demo này |
|---|---|
| Từ khóa (k = 7–9) | 5 chất: PM2.5, PM10, NO₂, CO, O₃ |
| Quốc gia (l = 50) | 63 tỉnh/thành (nồng độ tại tỉnh lỵ, mã ISO 3166-2 như Google Trends; giao diện hiện kèm tỉnh mới) |
| Tuần, ~17 năm | Tuần, 08/2022 → nay (~224 tuần; CAMS chỉ có từ 04/08/2022) |
| W<sub>key</sub>: nhóm từ khóa | Nhóm chất (ví dụ bụi + CO do đốt cháy ≠ O₃ quang hóa) |
| W<sub>loc</sub>: nhóm quốc gia | Nhóm tỉnh/vùng ô nhiễm |
| A: tăng/giảm, D: khuếch tán | Nhóm vùng nào đang xấu đi/cải thiện, ô nhiễm “chảy” từ nhóm vùng nào sang nhóm nào |
| Outlier | Tuần ô nhiễm bất thường, đối chiếu số điểm cháy FIRMS |
| Regime | Khi động học ô nhiễm thay đổi (MDL quyết định) |

## 2. Chạy demo

**Yêu cầu:** Linux/macOS/WSL, đã cài conda (Miniforge/Miniconda/Anaconda), có internet ở lần chạy đầu
(cài package, tải bản đồ nền). Không cần GPU. RAM ≥ 4 GB.

Đứng ở thư mục demo:

```bash
cd demos/vn-air
```

### Cách nhanh nhất – một lệnh

Dữ liệu (`data/processed/vn_air*.csv.gz`) và kết quả (`web/data/results.json`) đã có sẵn trong repo,
nên lệnh dưới chỉ tạo môi trường (lần đầu ~2–3 phút) rồi mở giao diện:

```bash
./run_demo.sh
```

Mở **http://127.0.0.1:8000** (script tự mở trình duyệt). `Ctrl+C` để dừng.

Các tùy chọn khác:

```bash
./run_demo.sh --run --quick
```

```bash
./run_demo.sh --run
```

```bash
./run_demo.sh --refresh-data
```

| Lệnh | Việc làm | Thời gian (laptop 16 nhân) |
|---|---|---|
| `./run_demo.sh` | chỉ mở giao diện với kết quả có sẵn | vài giây |
| `./run_demo.sh --run --quick` | chạy lại mô hình bản rút gọn (tập dượt) | ~1–2 phút |
| `./run_demo.sh --run` | chạy lại mô hình đầy đủ | ~4 phút (máy 8 nhân: ~8–10 phút) |
| `./run_demo.sh --refresh-data` | tải lại dữ liệu mới nhất rồi chạy đầy đủ | thêm ~10 phút tải (API giới hạn tần suất) |
| `--jobs 4` | giới hạn số tiến trình (máy ~8 GB RAM) | |
| `--port 8080` | đổi cổng web | |

### Chạy từng bước bằng tay

```bash
conda env create -f environment.yml
```

```bash
conda activate dtracker-vn-air
```

```bash
python src/fetch_data.py
```

```bash
python src/run_pipeline.py
```

```bash
python src/serve.py
```

- `fetch_data.py`: tải CAMS theo giờ tại tỉnh lỵ của 63 tỉnh/thành, gộp theo tuần, tải điểm cháy FIRMS. File thô được cache trong `data/raw/vn_air/` (không commit). Gặp HTTP 429 thì script tự chờ rồi thử lại.
- `run_pipeline.py`: MDL chọn rank → streaming (bản đầy đủ + bản bỏ diffusion) → baseline → diễn giải → dự báo tiến → ghi `web/data/results.json`, `outputs/`, `figures/`. Thêm `--quick` để chạy nhanh.
- `serve.py`: web server tĩnh (thư viện chuẩn Python). `--host 0.0.0.0` để máy khác trong cùng mạng LAN mở được.

Windows: dùng *Miniforge Prompt* và chạy các lệnh “bằng tay” ở trên (không dùng `run_demo.sh`).

## 3. Giao diện

| Tab | Nội dung | Dùng để nói gì khi thuyết trình |
|---|---|---|
| **Tổng quan** | ánh xạ paper → demo, KPI, phát hiện chính (tự sinh từ kết quả), quy trình | bài toán và đầu vào/đầu ra |
| **Dữ liệu** | bản đồ nồng độ trung bình, heatmap tỉnh (Bắc → Nam) × tuần, chuỗi của từng tỉnh | dữ liệu có mùa vụ và chênh lệch vùng rõ |
| **Lan truyền** | bản đồ nhóm tỉnh W<sub>loc</sub> + mũi tên khuếch tán, W<sub>key</sub>, ma trận A, ma trận dòng, quỹ đạo ẩn V(t); thanh trượt + nút ▶ để xem mô hình thay đổi qua từng cửa sổ streaming | **điểm mạnh diễn giải** của D-Tracker so với mô hình hộp đen |
| **Phân rã** | trend + seasonal + outlier cho từng tỉnh/chất, bảng outlier lớn nhất kèm số điểm cháy FIRMS | 3 thành phần của mô hình, outlier có ý nghĩa thực tế |
| **Dự báo & Streaming** | dự báo h = 4/8/13 tuần so với thực tế và baseline, mốc chuyển regime, dự báo tiến 13 tuần, bảng MAE/RMSE, chi phí MDL keep/switch, thời gian mỗi bước | streaming, MDL, độ chính xác, thời gian không đổi theo độ dài chuỗi |
| **Phương pháp** | tóm tắt mô hình, lý do chọn dữ liệu, giới hạn, biểu đồ MDL grid search | trả lời câu hỏi của thầy |

Nút ◐ ở góc phải đổi giao diện sáng/tối.

## 4. Cấu hình (`config.json`)

| Tham số | Giá trị | Ghi chú |
|---|---|---|
| `lc` | 104 | 2 năm, giống paper |
| `lf` | 13 | đánh giá tại h = 4, 8, 13 tuần |
| `dt` | 4 | cứ 4 tuần cập nhật streaming một lần |
| `seasonal_period` | 52 | |
| `rank_grid` | d<sub>k</sub> ∈ {2,3}, d<sub>l</sub> ∈ {2,3,4}, d<sub>s</sub> ∈ {0,1,2} | MDL chọn trên cửa sổ đầu tiên |
| `rank_bounds` | d<sub>k</sub> ∈ [1,3], d<sub>l</sub> ∈ [2,5], d<sub>s</sub> ∈ [0,2] | giới hạn của RankUpdate |

**Chuẩn hóa:** min-max **theo từng chất** (không phải toàn tensor như code gốc), vì CO lớn hơn PM2.5 hàng chục lần.
Trong mỗi chất vẫn giữ nguyên chênh lệch giữa các tỉnh, là điều kiện để khuếch tán có ý nghĩa.
File `vn_air.csv.gz` đã ở thang 0–100 theo từng chất nên vẫn chạy được bằng code gốc với `scale="full"`.

## 5. Mô hình dùng trong demo

Demo dùng `demos/common/dtracker_lite/`, **bản tự cài đặt rút gọn** (không copy code gốc), cung cấp đúng các chức năng ở
`docs/interfaces.md` mục 3. Khi `dtracker/` của #3/#4 xong, chỉ cần đổi import trong `src/run_pipeline.py`.

Khác biệt chính so với code gốc: tích phân ODE bằng RK4 vector hóa (thay `odeint` + `lmfit`), Jacobian sai phân tính
theo lô, giới hạn số vòng ALS (`max_iter`) để thời gian chạy có giới hạn.

## 6. Kết quả

Xem mục **Kết quả lần chạy** bên dưới (cập nhật sau mỗi lần chạy đầy đủ) và tab *Dự báo & Streaming* trên giao diện.
Số liệu gốc: `outputs/metrics.csv` (định dạng `dataset, method, horizon, metric, value` theo `docs/interfaces.md` mục 4)
và `outputs/summary.json`. Hình cho slide/report: `figures/vn_air_*.png`.

### Kết quả lần chạy 29/11/2026 (full mode)

Máy: Ryzen 9 8940HX (16 nhân / 32 luồng), 14 GB RAM, 16 worker. **Tổng thời gian 213 giây** (tải dữ liệu không tính).
Tensor **224 tuần × 5 chất × 63 tỉnh**, 08/08/2022 → 16/11/2026, 26 bước streaming.

**Sai số dự báo** (dữ liệu chuẩn hóa [0, 1] theo từng chất, sai số tại đúng bước t<sub>c</sub>+h, trung bình 26 cửa sổ):

| Phương pháp | MAE h=4 | MAE h=8 | MAE h=13 | RMSE h=13 |
|---|---|---|---|---|
| **D-Tracker** | 0.0646 | 0.0678 | 0.0710 | 0.0977 |
| D-Tracker bỏ diffusion | 0.0646 | 0.0676 | 0.0708 | 0.0976 |
| Naive | 0.0601 | 0.0767 | 0.0793 | 0.1082 |
| Seasonal naive (52 tuần) | 0.0628 | **0.0640** | **0.0687** | **0.0970** |
| ETS (Holt damped) | **0.0582** | 0.0725 | 0.0780 | 0.1059 |

Nhận xét trung thực:
- D-Tracker **tốt hơn Naive và ETS ở tầm xa** (h = 8, 13), nhưng **thua sát Seasonal naive** (MAE kém ~3–6%). Ở tầm ngắn (h = 4), ETS tốt nhất.
  Dữ liệu ô nhiễm có chu kỳ năm rất mạnh và nhiễu tuần lớn (do thời tiết), nên “lặp lại năm ngoái” là baseline rất khó thắng khi chỉ có ~4 năm dữ liệu.
- Bỏ diffusion gần như không đổi sai số: trên dữ liệu này, giá trị của diffusion nằm ở **khả năng diễn giải**, không ở độ chính xác (giống demo GTA và ablation của paper trên một số dataset).
- **MDL chọn (d<sub>k</sub>, d<sub>l</sub>, d<sub>s</sub>) = (2, 2, 2)** trên cửa sổ đầu, RankUpdate tăng lên (3, 2, 2) sau lần chuyển regime đầu tiên.

**Diễn giải (cửa sổ mới nhất, 11/2024 → 11/2026):**
- **Nhóm chất W<sub>key</sub>** tách đúng theo nguồn gốc vật lý:
  K1 = {PM2.5, PM10} (bụi), K2 = {O₃} (ô-zôn quang hóa, mùa khác với bụi), K3 = {NO₂, CO} (khí thải giao thông/đốt cháy).
- **Nhóm tỉnh W<sub>loc</sub>** không theo địa lý Bắc–Trung–Nam mà theo **mức đô thị hóa/công nghiệp**:
  L1 (22 tỉnh) = TP.HCM, Bình Dương, Đồng Nai, Hà Nội, Vĩnh Phúc, Phú Thọ, Hưng Yên, Bắc Ninh… (hai vùng kinh tế trọng điểm);
  L2 (41 tỉnh) = ven biển miền Trung, Quảng Ninh, miền núi và phần lớn ĐBSCL. Mô hình **không được cho tọa độ** mà vẫn tự gom như vậy.
- **Khuếch tán:** dòng mạnh nhất là **bụi (K1) từ L1 (đô thị/công nghiệp) → L2**. Đây là quan hệ mô tả giữa nhóm ẩn, không phải nhân quả.
- **A:** nhóm bụi ở L2 có A ≈ −1,8 (đang giảm trong cửa sổ), ô-zôn ở L1 có A ≈ +0,9 (đang tăng).
- **Regime:** MDL chuyển regime 2 lần, cửa sổ mới bắt đầu từ **10/07/2023** và **10/06/2024** (phát hiện sau đó 104 tuần).
- **Outlier:** ô bất thường nhất là tuần **30/01/2023** ở **Quảng Ninh và Hải Phòng** (PM10 ~190 µg/m³, z ≈ 13, ngay sau Tết Quý Mão);
  tuần đó vệ tinh ghi nhận 752 điểm cháy trên cả nước, 134 điểm trong Quảng Ninh. Tiếp theo là tuần 15/05/2023 ở Hải Phòng/Quảng Ninh
  và các đợt CO cao bất thường ở TP.HCM (09/2026). **Nhóm cần tự tra sự kiện tương ứng trước khi đưa lên slide.**
- **Thời gian mỗi bước** ~3–8 giây và không tăng theo độ dài chuỗi; hai bước ~20 giây là bước có RankUpdate.

**Hai thay đổi so với bản lite dùng cho demo GTA** (để ghi vào report, mục “khác biệt với code gốc”):
1. **Seasonal tuần hoàn:** S(time) chỉ có n<sub>p</sub> = 52 hàng, lặp lại trên cửa sổ và khi dự báo (đúng ký hiệu S(time) ∈ ℝ<sup>n<sub>p</sub>×d<sub>s</sub></sup> của paper). Bản cũ cho S(time) tự do dài L<sub>c</sub>, nên MDL luôn bỏ seasonal.
2. **Cost<sub>E</sub> dùng log-density Gaussian chính xác.** Code gốc chặn xác suất ở 1e-10, nên mỗi ô tốn tối đa ~33 bit, luôn thấp hơn ~42 bit để mã hóa một outlier. Hệ quả là outlier đơn lẻ không bao giờ được chọn (lần chạy thử với bản chặn: 0 outlier; bản chính xác: 14 ô trong top 40).

Ngoài ra, với **34 tỉnh mới** (gộp bằng trung bình), MDL chọn d<sub>s</sub> = 0, vì giảm sai số không đủ bù chi phí tham số seasonal. Với **63 tỉnh** (l ≈ 50 như paper), MDL chọn d<sub>s</sub> = 2. Vì vậy demo giữ 63 mã tỉnh, và tên tỉnh mới được hiển thị kèm trên giao diện.

## 7. Giới hạn cần nói rõ khi trình bày

- CAMS là **dữ liệu mô hình hóa + đồng hóa vệ tinh** (~40 km), không phải số đo trạm mặt đất.
- Chỉ có ~4,3 năm dữ liệu → ít cửa sổ đánh giá; đây là **demo thu nhỏ**, không phải tái hiện Table 3.
- Khuếch tán D là quan hệ **mô tả giữa các nhóm ẩn**, không phải nhân quả; mô hình không biết tỉnh nào kề tỉnh nào.
- FIRMS chỉ có file theo năm đến năm trước, nên tuần của năm hiện tại chưa có số điểm cháy.
- Mỗi tỉnh được đại diện bằng một điểm (tỉnh lỵ), không phải trung bình toàn tỉnh.

## 8. Cấu trúc thư mục

```
demos/vn-air/
├── README.md            # file này
├── run_demo.sh          # một lệnh: env → (dữ liệu) → (mô hình) → giao diện
├── environment.yml      # conda env "dtracker-vn-air"
├── config.json          # lc, lf, dt, rank grid, danh sách chất
├── provinces.csv        # 63 tỉnh (mã ISO) → tỉnh mới 2025, tọa độ tỉnh lỵ, vùng
├── src/
│   ├── fetch_data.py    # tải CAMS + FIRMS → data/processed/vn_air*.csv.gz
│   ├── run_pipeline.py  # D-Tracker + baseline → web/data/results.json
│   └── serve.py         # web server tĩnh
├── web/                 # giao diện (HTML/CSS/JS + Plotly, chạy offline)
│   ├── index.html, styles.css, js/app.js
│   ├── data/results.json
│   └── vendor/          # plotly.min.js, bản đồ nền (tự tạo khi chạy serve.py, không commit)
├── outputs/             # metrics.csv, summary.json
└── figures/             # PNG cho slide/report
```

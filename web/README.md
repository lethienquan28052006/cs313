# `web/` — Demo D-Tracker Việt Nam

```
./run.sh
 ├─ data_sources/airquality.py   tải các giờ còn thiếu từ Open-Meteo (63 tỉnh × 6 chất) -> file theo giờ + file trung bình ngày
 ├─ web/store.py                 chạy / resume stream D-Tracker -> data/processed/state/<ds>.state.json.gz
 └─ web/server.py                FastAPI: /api/* + trang tĩnh web/static (Plotly để sẵn, không cần node)
```

## Ba màn hình

1. **Tổng quan**
   - Bản đồ 63 tỉnh, có 3 chế độ: giá trị hiện tại, giá trị dự báo, nhóm vùng.
   - Các câu diễn giải tự động cho bước đang chọn.
   - Chuỗi đầy đủ kèm dự báo trượt (mỗi bước stream dự báo trước *h* giờ/ngày), nền tô màu theo regime.
   - Thanh trượt và nút ▶ để phát lại từng bước stream.
2. **D-Tracker dự đoán thế nào**
   - Cửa sổ hiện tại và dự báo.
   - Ba lớp phân rã X_d, X_s, X_o.
   - Động lực ẩn W_core (nghiệm ODE, có phần ngoại suy).
   - So sánh MDL giữa giữ và chuyển regime.
   - Heatmap W_key và W_loc.
3. **Xu hướng và lan truyền**
   - Bản đồ mũi tên khuếch tán giữa các nhóm vùng.
   - Bảng tốc độ tăng a và thay đổi xu hướng.
   - Dòng thời gian regime.
   - MAE của D-Tracker so với dự báo giữ nguyên giá trị cuối.

## API

| Endpoint | Nội dung |
|---|---|
| `GET /api/datasets` | danh sách dataset |
| `GET /api/{ds}/meta` | cấu hình, từ khóa, địa điểm, regime, tóm tắt từng bước (MAE) |
| `GET /api/{ds}/step/{i}?kw&loc&h` | chi tiết một bước (`i = -1` là bước mới nhất) |
| `GET /api/{ds}/series?kw&loc&h` | chuỗi thật và dự báo trượt |
| `POST /api/{ds}/refresh`, `GET /api/{ds}/status` | tải dữ liệu mới rồi chạy tiếp stream (chạy nền) |

## Lưu ý trung thực

- Open-Meteo dùng mô hình CAMS, nên đây là **dữ liệu mô hình hóa, không phải số đo trạm**. UI có ghi rõ.
- Dùng 63 tỉnh trước sáp nhập 2025 (mã ISO 3166-2:VN, cùng mã với Google Trends), mỗi tỉnh lấy tọa độ tỉnh lỵ. Lưới CAMS khoảng 0,4°, nên các tỉnh sát nhau có thể nhận cùng một ô lưới.
- Bản theo giờ cho D-Tracker một chu kỳ rõ (ngày–đêm). Trên dữ liệu thử, MDL tự chọn d_s ≥ 1 và dự báo 48h tốt hơn cách giữ nguyên giá trị cuối. Bản theo ngày không có chu kỳ tuần rõ nên dự báo gần như chỉ là đường xu hướng.
- Chuẩn hóa min–max theo từng chất. Hằng số được cố định ở lần chạy đầu để các lần cập nhật sau giữ nguyên thang đo.
- Câu diễn giải chỉ nói mức tăng/giảm và hướng lan, **không suy diễn nguyên nhân**.

## Kết quả dự báo (MAE trên thang chuẩn hóa, so với cách giữ nguyên giá trị cuối)

| Dataset | D-Tracker | Giữ nguyên giá trị cuối | Ghi chú |
|---|---|---|---|
| Không khí theo giờ (63 tỉnh, 48h) | **0,046** | 0,056 | có chu kỳ 24h, MDL chọn d_s ≥ 1 |
| Không khí theo ngày (63 tỉnh, 14 ngày) | 0,045 | 0,044 | không có chu kỳ rõ, dự báo gần như chỉ là xu hướng |
| COVID-19 (48 nước, 21 ngày) | 0,105 | 0,048 | ODE ngoại suy hàm mũ vọt quá ở các đợt bùng phát (Omicron) |
| Mua sắm, Google Trends (13 tuần) | 0,081 | 0,069 | dữ liệu nhiễu, tensor nhỏ |

COVID dùng chuẩn hóa `each` (mỗi chuỗi quốc gia × chỉ số có thang [0, 1] riêng, có trong code gốc). Nhờ vậy thời điểm làn sóng dịch quyết định nhóm, thay vì quy mô dân số. Dữ liệu được cắt ở ngày 13/09/2022 vì từ 14/09 phần lớn các nước báo cáo 0 (nguồn dừng cập nhật).

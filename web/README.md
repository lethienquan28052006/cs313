# `web/` — Demo D-Tracker Việt Nam

```
./run.sh
 ├─ data_sources/airquality.py   tải các ngày còn thiếu từ Open-Meteo (34 tỉnh × 6 chất, trung bình ngày)
 ├─ web/store.py                 chạy / resume stream D-Tracker -> data/processed/state/<ds>.state.json.gz
 └─ web/server.py                FastAPI: /api/* + trang tĩnh web/static (Plotly để sẵn, không cần node)
```

## Ba màn hình

1. **Tổng quan**
   - Bản đồ 34 tỉnh, có 3 chế độ: giá trị hiện tại, giá trị dự báo, nhóm vùng.
   - Các câu diễn giải tự động cho bước đang chọn.
   - Chuỗi đầy đủ kèm dự báo trượt (mỗi bước stream dự báo trước *h* ngày), nền tô màu theo regime.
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
- Mỗi tỉnh lấy tọa độ trung tâm hành chính, nên một điểm đại diện cho cả tỉnh sau sáp nhập.
- Chuẩn hóa min–max theo từng chất. Hằng số được cố định ở lần chạy đầu để các lần cập nhật sau giữ nguyên thang đo.
- Câu diễn giải chỉ nói mức tăng/giảm và hướng lan, **không suy diễn nguyên nhân**.

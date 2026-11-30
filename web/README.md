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
   - Chỉ số hiện tại/dự báo và nhận định nổi bật cho bước đang chọn; các nhận định còn lại nằm trong phần mở rộng.
   - Chuỗi đầy đủ kèm dự báo trượt (mỗi bước stream dự báo trước *h* giờ/ngày/tuần), nền tô màu theo regime.
   - Thanh trượt và nút ▶ để phát lại từng bước stream.
2. **Bên trong mô hình**
   - Cửa sổ hiện tại và dự báo. Nút chọn *h* cắt trace dự báo, trend và phần thực tế được reveal đúng tới `horizon_date`; vùng highlight kết thúc cùng mốc và subtitle ghi rõ `+h → ngày đích`. API vẫn trả đủ chuỗi forecast `lf` đã lưu, frontend chỉ slice prefix `h`, không refit hay thay đổi hệ số.
   - Ba lớp phân rã X_d, X_s, X_o.
   - Động lực ẩn W_core (nghiệm ODE, có phần ngoại suy).
   - So sánh MDL giữa giữ và chuyển regime.
   - Heatmap W_key và W_loc.
   - **Ma trận A / Tensor D theo regime**: dropdown chọn bất kỳ regime, chế độ A/D và selector K_i cho D. A[i][j] nằm ở hàng K_i/cột L_j. D được trình bày dòng=nguồn j', cột=đích j để đọc mũi tên, giá trị chính xác là D[i][j][j']. Dữ liệu lấy từ `regime.model` chứ không nhầm với `step.window_model`; regime pin độc lập với forecast step và reset theo step khi đổi step/dataset.
3. **Lan truyền**
   - Bản đồ mũi tên khuếch tán giữa các nhóm vùng.
   - Bảng tốc độ tăng a và thay đổi xu hướng.
   - Dòng thời gian regime.
   - MAE của D-Tracker so với dự báo giữ nguyên giá trị cuối.

Giao diện Aurora dùng HTML/CSS/JavaScript thuần, không tải font hay asset từ mạng. Các giải thích kỹ thuật, nguồn/lưu ý dữ liệu và log cập nhật nằm trong control mở rộng dùng được bằng bàn phím; lỗi cập nhật vẫn được mở rõ. Hiệu ứng nền/chuyển cảnh tự tắt khi hệ điều hành bật **Reduce Motion**.

Ở **Tổng quan**, thẻ **Dự báo** hướng dẫn từng bước: **Dữ kiện đã biết → Dự báo đã tính → Đối chiếu thực tế**. Vùng tô nhạt từ `window[0]` tới `window[1]` là input window thật của bước đang xem. Đường **Lịch sử trước input window** lấy raw series đã tải sẵn để thêm tối đa `min(24, max(1, floor(lc × 10%)))` mốc ngay trước window, chỉ làm bối cảnh và không nằm trong input mô hình. Nếu window bắt đầu ở đầu dataset thì không có context; nếu history ngắn hơn quota, caption ghi đúng số mốc thật có sẵn, không backfill giả. Backend đã lưu model/forecast của từng bước; frontend chỉ phát lại, không giả lập lượt fit mới. Khi đổi dataset/bước/keyword/vị trí/horizon, render cũ bị xóa ngay và controls tạm khóa cho tới khi detail đúng selection đã tải xong. Dữ liệu thực tế tương lai chỉ mở ở bước đối chiếu; MAE và baseline được tính trên cùng những điểm thật có sẵn, rõ số bước nếu chưa đủ horizon. Chế độ **Toàn cảnh toàn bộ dataset** nằm trong control mở rộng và vẫn phân biệt rolling forecast ngoài mẫu với fit trong window.

4. **Đánh giá** (khi dataset có file `data/processed/eval/<ds>.eval.json`)
   - MAE/RMSE theo tầm dự báo h của D-Tracker, ba ablation (không khuếch tán, không mùa vụ, không RankUpdate) và ba baseline (giữ tuần cuối, lặp cùng kỳ năm trước, trung bình cửa sổ).
   - Tính như Table 3 của paper: dự báo điểm cách cuối cửa sổ h bước, trên tensor đã chuẩn hóa, trung bình mọi ô và mọi bước có giá trị thật.
   - Tạo bằng `python -m web.evaluate <ds>` (chạy sau `python -m web.store <ds>`); kết quả dạng bảng nằm ở `data/processed/eval/<ds>.metrics.csv` theo định dạng `docs/interfaces.md`.

Mở thẳng một dataset bằng `?ds=<id>`, ví dụ `http://localhost:8000/?ds=disease`.

## Dataset `disease`: mức quan tâm dịch bệnh

- `data_sources/disease_trends.py` tải Google Trends cho 9 topic bệnh × 48 quốc gia của paper. Mỗi nước gồm 2 cửa sổ 5 năm (chồng nhau ~27 tuần) × 2 nhóm 5 topic (chung topic Cúm làm neo), tổng 192 truy vấn. Mọi phản hồi được cache trong `data/raw/disease_trends/`, nên tải dở có thể chạy lại để tiếp tục.
- Chuẩn hóa `each`: mỗi cặp (bệnh, nước) về [0, 1], để thời điểm mùa và đợt bùng phát quyết định nhóm, không phải độ phổ biến của từ khóa.
- Lưu ý: Google Trends là mẫu lấy ngẫu nhiên và làm tròn 0–100 mỗi truy vấn, nên tải lại sẽ ra số hơi khác. Đây là **mức quan tâm tìm kiếm**, không phải số ca bệnh.

## API

| Endpoint | Nội dung |
|---|---|
| `GET /api/datasets` | danh sách dataset |
| `GET /api/{ds}/meta` | cấu hình, từ khóa, địa điểm, regime, tóm tắt từng bước (MAE) |
| `GET /api/{ds}/step/{i}?kw&loc&h` | chi tiết một bước (`i = -1` là bước mới nhất) |
| `GET /api/{ds}/series?kw&loc&h` | chuỗi thật và dự báo trượt |
| `GET /api/crypto/group_series?i&loc&lookback` | giá thật tới cutoff + chuẩn hóa mốc 100 của các coin cùng nhóm Wloc |
| `GET /api/{ds}/regime/{id}` | ma trận A/D đầy đủ precision và nhóm thành viên từ đúng `regime.model`; `-1` là regime mới nhất |
| `GET /api/{ds}/eval` | baseline/ablation đã tính trước (`available: false` nếu chưa có) |
| `POST /api/{ds}/refresh`, `GET /api/{ds}/status` | tải dữ liệu mới rồi chạy tiếp stream (chạy nền; status có last success/snapshot/error) |

## Lưu ý trung thực

- Open-Meteo dùng mô hình CAMS, nên đây là **dữ liệu mô hình hóa, không phải số đo trạm**. UI có ghi rõ.
- Dùng 63 tỉnh trước sáp nhập 2025 (mã ISO 3166-2:VN, cùng mã với Google Trends), mỗi tỉnh lấy tọa độ tỉnh lỵ. Lưới CAMS khoảng 0,4°, nên các tỉnh sát nhau có thể nhận cùng một ô lưới.
- Bản theo giờ cho D-Tracker một chu kỳ rõ (ngày–đêm). Trên dữ liệu thử, MDL tự chọn d_s ≥ 1 và dự báo 48h tốt hơn cách giữ nguyên giá trị cuối. Bản theo ngày không có chu kỳ tuần rõ nên dự báo gần như chỉ là đường xu hướng.
- **`vn_air` (Không khí · theo tuần)** là snapshot lịch sử 224 tuần từ nhánh `demo/vn-air-quality`, gồm CO, NO₂, O₃, PM10 và PM2.5 (không có SO₂). CSV nguyên bản giữ μg/m³ cho API/UI; pipeline nội bộ chuẩn hóa về [0, 1], tương đương file tham chiếu 0–100 chia cho 100. Dataset dùng chế độ REPLAY, không gọi fetcher của hai bản theo giờ/ngày. `vn_air_fires.csv` là dữ liệu NASA FIRMS bổ sung để tham khảo nguồn gốc, chưa được đưa vào mô hình hay causal claims.
- **`device` (Thiết bị)** là file gốc từ kho D-Tracker của tác giả, giới hạn 2010–2022 thành 678 tuần × 8 từ khóa × 48 quốc gia. Loader cộng các duplicate keys theo upstream và chuẩn hóa min–max toàn tensor. REPLAY hỗ trợ horizon 1/4/8/13/26/39 tuần, mặc định 13 tuần; mở rộng này không đổi horizon của các dataset cũ.
- **`pythonlib`** dùng cùng contract trên với 7 thư viện Python × 48 quốc gia, cũng 678 tuần và chế độ REPLAY.
- **`programming`** dùng cùng contract với 9 ngôn ngữ/công nghệ × 48 quốc gia; các dòng duplicate 2013/2019 (kể cả giá trị hơi khác nhau) được cộng theo upstream, không lấy trung bình.
- **`crypto` (Crypto Narrative Radar)** lấy Binance Spot klines công khai, không API key. Tensor `(T,3,15)`: `close_price`, `quote_volume`, `trade_count` × BTC, ETH, SOL, BNB, AVAX, SUI, RENDER, FET, TAO, DOGE, PEPE, WIF, LINK, UNI, AAVE. Timestamp là cuối khoảng 5 phút đã đóng UTC; mỗi timestamp phải đủ 45 ô hữu hạn không âm, không zero-fill dữ liệu thiếu. Trade count là số giao dịch, không phải lượt tìm kiếm.
- Cấu hình crypto: `lc=576` (48h), `lf=12` (1h), `period=288` (24h), `dt=1`, `time_scale=12`, horizon `1/3/6/12`, mặc định `6` = 30 phút. `max_each` đặt `lo=0`, `hi=max` từ 576 mốc đầu rồi đóng băng khi resume; giá trị mới được vượt 1 và không bị clip. Đây là ngoại lệ causal cho live crypto, không phải min-max toàn lịch sử.
- `python -m data_sources.crypto` tải 3 ngày ban đầu hoặc nối các khoảng mới; `python -m web.store crypto` precompute/resume. Ghi dữ liệu và state đều qua file tạm thay thế nguyên tử; lỗi fetch giữ snapshot tốt trước và status hiển thị `STALE` thay vì giả LIVE mới.
- `CRYPTO_AUTO=1` cho phép updater nền mỗi 5 phút qua FastAPI lifespan. `run.sh` mặc định bật khi có fetch và đặt `CRYPTO_AUTO=0` khi `SKIP_FETCH=1`, trừ khi người dùng ghi đè rõ. Browser chỉ tự nạp snapshot mới ở Overview/bước mới nhất/phase 0 không playback và giữ metric/coin/horizon/view/disclosure; `interactionSerial` chặn response meta cũ sau thao tác người dùng. Khi đang xem lịch sử/forecast, nút **Nạp snapshot mới** làm GET và không kích hoạt fit khác.
- Writer crypto của CLI/server dùng chung POSIX lock `data/processed/.locks/crypto.lock` xung quanh source/build/fetch+build; source/state dùng unique file tạm thay vì `.tmp` cố định. API cache generation ngăn request cũ reinsert sau invalidate. Response thiếu mốc mới nhất đã close là lỗi stale, không được ghi thành công no-op.
- Crypto raw series/step giữ precision cho tài sản giá rất nhỏ như PEPE. UI dùng significant digits và MAE trên cùng các giá trị raw chính xác, không làm tròn thành 0 trước khi tính sai số.
- Giao diện crypto dùng cột chủ đề cố định và màu là nhóm Wloc tự học. Panel mở rộng rebased giá thật từng coin về 100 giúp so sánh xu hướng nhưng hover vẫn cho giá USDT thật. Mũi tên dùng instantaneous flux, **không phải dòng tiền thật**; demo không có tín hiệu mua/giữ/bán.
- Snapshot crypto 3 ngày đầu (864 mốc, 288 steps/2 regimes, 282 điểm h=6 có thực tế): fit all-cell normalized MAE `0,031921`; h=6 D-Tracker `0,037362`, persistence `0,042740`. Đây là số đo tổng hợp ba metric trên một snapshot, không phải bằng chứng lợi nhuận hay chiến thắng mọi tập/thời điểm.
- Chuẩn hóa min–max theo từng chất cho các dataset không khí và các scale tương ứng của những dataset khác. Hằng số được cố định ở lần chạy đầu để các lần cập nhật sau giữ nguyên thang đo; riêng crypto dùng `max_each` như trên.
- Câu diễn giải chỉ nói mức tăng/giảm và hướng lan, **không suy diễn nguyên nhân**.

## Kết quả dự báo (MAE trên thang chuẩn hóa, so với cách giữ nguyên giá trị cuối)

| Dataset | D-Tracker | Giữ nguyên giá trị cuối | Ghi chú |
|---|---|---|---|
| Không khí theo giờ (63 tỉnh, 48h) | **0,046** | 0,056 | có chu kỳ 24h, MDL chọn d_s ≥ 1 |
| Không khí theo ngày (63 tỉnh, 14 ngày) | 0,045 | 0,044 | không có chu kỳ rõ, dự báo gần như chỉ là xu hướng |
| COVID-19 (48 nước, 21 ngày) | 0,105 | 0,048 | ODE ngoại suy hàm mũ vọt quá ở các đợt bùng phát (Omicron) |
| Mua sắm, Google Trends (13 tuần) | 0,081 | 0,069 | dữ liệu nhiễu, tensor nhỏ |

COVID dùng chuẩn hóa `each` (mỗi chuỗi quốc gia × chỉ số có thang [0, 1] riêng, có trong code gốc). Nhờ vậy thời điểm làn sóng dịch quyết định nhóm, thay vì quy mô dân số. Dữ liệu được cắt ở ngày 13/09/2022 vì từ 14/09 phần lớn các nước báo cáo 0 (nguồn dừng cập nhật).

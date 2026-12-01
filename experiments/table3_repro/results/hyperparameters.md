# Hyperparameters — bản dễ hiểu

Các giá trị lấy từ code và kết quả chạy. Bản kỹ thuật đầy đủ nằm ở `../HYPERPARAMETERS.md`.

**Ký hiệu chung**
- **lc**: độ dài cửa sổ đầu vào, tức là model nhìn lại bao nhiêu bước để dự báo. GoogleTrends tính theo tuần, Covid tính theo ngày.
- **lf**: dự báo xa bao nhiêu bước. GoogleTrends dùng 13/26/39 tuần (3/6/9 tháng), Covid dùng 7/14/21 ngày.
- **MAE, RMSE**: sai số trung bình, càng nhỏ càng tốt. Dữ liệu được chuẩn hóa về [0, 1], bảng kết quả nhân 100.

---

## 1. D-Tracker

**Ý tưởng:** D-Tracker tách dữ liệu (từ khóa × quốc gia × tuần) thành 3 phần:

| Phần | Nghĩa |
|---|---|
| **Xu hướng** | vài "đường quan tâm ẩn", tự tăng/giảm (reaction) và lan từ nhóm nước này sang nhóm nước khác (diffusion) |
| **Mùa vụ** | mẫu lặp lại hằng năm, ví dụ iPhone ra mắt mỗi mùa thu |
| **Ngoại lai** | các đỉnh bất thường, được tách riêng để không làm lệch xu hướng |

Dữ liệu chạy dạng dòng (stream): cứ 4 tuần model kiểm tra một lần xem có nên đổi sang model mới hay không. Quyết định dựa trên tiêu chí MDL: model nào mô tả dữ liệu "rẻ" hơn (ít bit hơn) thì thắng.

**Thiết lập khi chạy** (giống `bin/run.sh` của tác giả):

| Tham số | Giá trị | Nghĩa |
|---|---|---|
| lc | 104 (Covid 56) | nhìn lại 2 năm (Covid 8 tuần) |
| lf | 39 (Covid 21) | dự báo xa nhất |
| init | 0 hoặc 1 | 0: bắt đầu với kích thước cố định (3, 2, 1). 1: tự tìm kích thước tốt nhất bằng MDL |
| maxdk / maxdl / maxds | 4 / 4 / 2 | số đường ẩn, nhóm nước và mẫu mùa vụ tối đa |
| rankupdate | 1 (bật) | cho phép model tự thêm hoặc bớt đường ẩn và nhóm nước khi dữ liệu thay đổi |
| outlier | 1 (bật) | tách các đỉnh bất thường |
| seasonal_period | 52 | chu kỳ mùa vụ là 52 tuần (1 năm) |
| stl | 0 (tắt) | không dùng phân rã STL lúc khởi tạo |

**Model tự học, không cần chỉnh tay:**

| Ký hiệu | Nghĩa |
|---|---|
| dk | số đường quan tâm ẩn (số "chủ đề" quan tâm) |
| dl | số nhóm quốc gia có hành vi giống nhau |
| ds | số mẫu mùa vụ |
| A | tốc độ tăng hoặc giảm của mỗi đường ẩn trong mỗi nhóm nước |
| D | độ mạnh của sự lan truyền quan tâm từ nhóm nước này sang nhóm nước khác |
| W(key) | mỗi từ khóa thuộc đường ẩn nào |
| W(loc) | mỗi quốc gia thuộc nhóm nào (màu trên bản đồ ở Fig. 1b và Fig. 5) |

**Ablation (Fig. 3)**: mỗi lần chạy tắt đúng 1 phần của model:

| Biến thể | Thay đổi |
|---|---|
| bỏ lan truyền | ablation_diffusion = 1 |
| bỏ mùa vụ | ablation_seasonal = 1 |
| bỏ ngoại lai | outlier = 0 |
| bỏ RankUpdate | rankupdate = 0 |

---

## 2. DISMO

Không tinh chỉnh tham số. Dùng mặc định của repo DISMO; model tự chọn số thành phần bằng grid search.

| Tham số | Giá trị | Nghĩa |
|---|---|---|
| c, s | 2–8 | số thành phần ẩn, model tự chọn |
| n_season | 52 (Covid 7) | chu kỳ mùa vụ |
| window | 104 (Covid 56) | độ dài cửa sổ |

---

## 3. Các baseline được tinh chỉnh

**Cách tinh chỉnh** (theo paper, Phụ lục B.1):
- Train trên 2010–2014, chọn tham số theo kết quả trên năm 2015 (Covid: train năm 2020, chọn theo tháng 1/2021).
- Sau đó train lại mỗi năm (Covid: mỗi tháng) trên toàn bộ dữ liệu trước thời điểm dự báo.
- Tất cả dùng Adam, batch 32.

| Model | Số lần thử | Epoch tối đa | Dừng sớm sau |
|---|---|---|---|
| PatchTST | 5 | 30 | 5 epoch không cải thiện |
| Autoformer | 20 | 100 | 10 epoch không cải thiện |
| DeepAR | 20 | 100 | 10 epoch không cải thiện |
| LaST | 5 | 30 | 5 epoch không cải thiện |

### PatchTST

Transformer chia chuỗi thành các đoạn ngắn (patch), mỗi đoạn là một "token". Mỗi chuỗi được chuẩn hóa riêng theo mức gần đây của nó (RevIN). Lưu ý: PatchTST chỉ được tinh chỉnh với ngân sách nhỏ (5 lần thử, tối đa 30 epoch).

| Tham số | Nghĩa |
|---|---|
| patch | mỗi đoạn dài bao nhiêu bước |
| heads | số "góc nhìn" attention song song |
| lr | tốc độ học |
| dropout | tỉ lệ tắt ngẫu nhiên nơ-ron để chống học vẹt |

Cố định: d_model 16, d_ff 128, 3 lớp, stride = patch, bật RevIN.

Giá trị được chọn:

| Dataset | patch | heads | lr | dropout | lc |
|---|---|---|---|---|---|
| Device | 16 | 8 | 1e-3 | 0 | 52 |
| Pythonlib | 16 | 8 | 1e-3 | 0 | 52 |
| VoD | 16 | 8 | 1e-3 | 0 | 52 |
| Chatapp | 16 | 8 | 1e-3 | 0 | 52 |
| Language | 4 | 4 | 1e-3 | 0.1 | 104 |
| Covid-19 | 4 | 16 | 1e-3 | 0.3 | 56 |

### Autoformer

Transformer tìm các chu kỳ lặp lại trong chuỗi bằng auto-correlation.

| Tham số | Nghĩa |
|---|---|
| heads | số "góc nhìn" attention song song |
| enc / dec | số lớp encoder / decoder (độ sâu) |
| factor | dùng bao nhiêu độ trễ (lag) tương quan mạnh nhất |
| lr | tốc độ học |
| d_model | độ rộng mỗi lớp. Bản chính = 512 (mặc định repo), bản nhỏ = 64 |

Giá trị được chọn, bản chính d_model 512:

| Dataset | heads | enc | dec | factor | lr | lc |
|---|---|---|---|---|---|---|
| Device | 8 | 2 | 2 | 3 | 1e-3 | 52 |
| Pythonlib | 8 | 3 | 2 | 3 | 1e-4 | 52 |
| VoD | 4 | 2 | 1 | 2 | 1e-4 | 52 |
| Chatapp | 4 | 3 | 1 | 3 | 1e-3 | 52 |
| Language | 8 | 3 | 2 | 3 | 1e-4 | 52 |
| Covid-19 | 8 | 1 | 1 | 2 | 1e-3 | 56 |

Giá trị được chọn, bản nhỏ d_model 64:

| Dataset | heads | enc | dec | factor | lr | lc |
|---|---|---|---|---|---|---|
| Device | 4 | 1 | 3 | 3 | 1e-3 | 104 |
| Pythonlib | 4 | 3 | 1 | 2 | 1e-3 | 52 |
| VoD | 4 | 1 | 1 | 3 | 1e-3 | 52 |
| Chatapp | 4 | 1 | 1 | 2 | 1e-3 | 52 |
| Language | 16 | 3 | 2 | 3 | 1e-3 | 104 |
| Covid-19 | 4 | 2 | 1 | 2 | 1e-3 | 56 |

### DeepAR

Mạng LSTM tự hồi quy. Một model chung được học cho tất cả các chuỗi (từ khóa × quốc gia). Model dự báo cả một phân phối xác suất; con số dự báo cuối cùng là trung vị của 100 mẫu.

| Tham số | Nghĩa |
|---|---|
| layers | số lớp LSTM |
| hidden | số nơ-ron mỗi lớp |
| lr | tốc độ học |
| dropout | tỉ lệ tắt ngẫu nhiên nơ-ron để chống học vẹt |

Giá trị được chọn:

| Dataset | layers | hidden | lr | dropout | lc |
|---|---|---|---|---|---|
| Device | 3 | 256 | 1e-3 | 0.1 | 104 |
| Pythonlib | 4 | 32 | 5e-3 | 0 | 52 |
| VoD | 2 | 32 | 1e-4 | 0.3 | 104 |
| Chatapp | 3 | 32 | 1e-4 | 0 | 156 |
| Language | 3 | 128 | 5e-3 | 0.3 | 104 |
| Covid-19 | 2 | 128 | 1e-4 | 0.2 | 56 |

### LaST (chỉ chạy Language)

Model tách chuỗi thành biểu diễn xu hướng và mùa vụ.

| Tham số | Giá trị | Nghĩa |
|---|---|---|
| latent | 128 | kích thước không gian biểu diễn ẩn |
| dropout | 0.3 | chống học vẹt |
| lr | 1e-3 | tốc độ học |
| lc | 104 | độ dài cửa sổ |

Các dataset khác không chạy LaST vì latent 128 cần khoảng 24 GB RAM mỗi job.

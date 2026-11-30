# D-Tracker — Outline slide (bản dựng lại)

> Paper: Higashiguchi et al., *D-Tracker: Modeling Interest Diffusion in Social Activity Tensor Data Streams*, KDD 2025 (arXiv:2505.00242).
> Tổng thời gian: **35 phút** = **khoảng 20–21 phút trình bày paper** + **15 phút demo** (slide chương 05) + Q&A.
> Người nghe: biết ML/data mining cơ bản, **không** cần theo được chứng minh. Mỗi khái niệm đi theo thứ tự:
> **câu hỏi → trực giác/ví dụ → công thức tối thiểu → nói lại công thức bằng lời.**
> Phần tối ưu nặng toán → chỉ giữ ý tưởng ở main deck, công thức đầy đủ để ở **Appendix**.

---

## 0. Mạch kể chuyện (một câu cho mỗi phần)

1. **Vấn đề:** Lượt tìm kiếm theo *từ khóa × địa điểm × thời gian* rất có giá trị, nhưng nó là một luồng dữ liệu lớn, trộn nhiều loại tín hiệu và thay đổi liên tục.
2. **Ý tưởng:** Tách dữ liệu thành *xu hướng + lan truyền*, *mùa vụ*, *bất thường*; nén phần xu hướng vào vài “nhóm ẩn” và để một phương trình phản ứng–khuếch tán sinh ra nó.
3. **Tìm tham số:** Sửa lần lượt từng nhóm tham số (ALS); dùng MDL (“mô hình nào nén dữ liệu tốt nhất”) để tự chọn mọi thứ còn lại, kể cả lúc nào đổi mô hình.
4. **Kết quả:** Dự báo chính xác hơn, nhanh hơn, và *đọc được* câu chuyện lan truyền (ví dụ iPhone, pandas).

---

## 1. Bảng thời gian (ước lượng)

| # | Slide | Phần | Thời lượng | Cộng dồn |
|---|---|---|---|---|
| 1 | Cover | — | 0:20 | 0:20 |
| S0 | Nội dung | — | 0:10 | 0:30 |
| S1 | Chương 01 | I. Vấn đề | 0:05 | 0:35 |
| 2 | Dữ liệu hoạt động xã hội | I | 0:50 | 1:25 |
| 3 | Dữ liệu là một tensor 3 chiều | I | 0:50 | 2:15 |
| 4 | Thách thức của bài toán | I | 0:50 | 3:05 |
| 5 | Bài toán: stream forecasting | I | 0:40 | 3:45 |
| 6 | D-Tracker nhắm tới điều gì | I | 0:30 | 4:15 |
| S2 | Chương 02 | II. Mô hình | 0:05 | 4:20 |
| 7 | Ý tưởng tổng quan (1) | II | 0:40 | 5:00 |
| 8 | Gom nhóm từ khóa và địa điểm | II | 0:35 | 5:35 |
| 9 | Phân rã Tucker: cấu trúc 3 ma trận (2) | II | 0:35 | 6:10 |
| 10 | Lát cắt W(core) tại t và t+1 | II | 0:45 | 6:55 |
| 11 | Phản ứng và khuếch tán ngoài đời | II | 0:35 | 7:30 |
| 12 | Phương trình phản ứng–khuếch tán (3) | II | 0:45 | 8:15 |
| 13 | Definition 1 | II | 0:30 | 8:45 |
| 14 | f_θ sinh W(core) từ w₀ | II | 0:35 | 9:20 |
| 15 | Chạy tiếp f_θ: W(core) tương lai | II | 0:30 | 9:50 |
| 16 | Vì sao cần ×key W(key), ×loc W(loc) + pipeline dự báo | II | 0:50 | 10:40 |
| 17 | Definition 2 | II | 0:30 | 11:10 |
| 18 | Tính diễn giải của θ_d | II | 0:40 | 11:50 |
| 19 | Seasonal tensor: công thức (4) và giải thích | II | 0:35 | 12:25 |
| 20 | Nhiều mẫu mùa vụ cộng chồng lên nhau | II | 0:40 | 13:05 |
| 21 | Khôi phục một điểm của seasonal | II | 0:25 | 13:30 |
| 22 | Definition 3 | II | 0:20 | 13:50 |
| 23 | Outlier tensor | II | 0:25 | 14:15 |
| 24 | Tổng hợp tham số (Def. 4, 5) | II | 0:35 | 14:50 |
| S3 | Chương 03 | III. Tìm tham số | 0:05 | 14:55 |
| 25 | Vòng lặp streaming | III | 0:40 | 15:35 |
| 26 | ModelEstimation | III | 0:50 | 16:25 |
| 27 | MDL và ModelUpdate | III | 0:50 | 17:15 |
| S4 | Chương 04 | IV. Thực nghiệm | 0:05 | 17:20 |
| 28 | Thiết lập thực nghiệm | IV | 0:30 | 17:50 |
| 29 | Kết quả đầy đủ: Table 3 | IV | 0:25 | 18:15 |
| 30 | Q1: đọc bảng | IV | 0:25 | 18:40 |
| 31 | Q2: tốc độ | IV | 0:25 | 19:05 |
| 32 | Q3: câu chuyện lan truyền | IV | 0:40 | 19:45 |
| 33 | Ablation | IV | 0:20 | 20:05 |
| 34 | Kết quả nhóm reproduce | IV | 0:40 | 20:45 |
| 35 | Takeaways và hạn chế | IV | 0:30 | 21:15 |
| 36 | **Demo** (slide chương 05) | — | 15:00 | 36:15 |
| 37 | Cảm ơn / Q&A | — | — | — |
| S5, A1–A8 | Phụ lục (không tính giờ) | — | — | — |

Phần paper ước lượng khoảng 21 phút. Chỗ cắt để về 20 phút: slide 11 chỉ nói ví dụ iPhone, slide 15 nói gộp với slide 14, slide 30 chỉ đọc hai hộp kết luận, slide 33 lướt nhanh.

---

## 2. Chi tiết từng slide

### Slide 1 — Cover
- Logo UIT; CS313 · Đồ án Data Mining; D-Tracker + tên tiếng Anh của paper; Giảng viên TS. Võ Nguyễn Lê Duy; Nhóm 3 (6 thành viên kèm MSSV); tác giả paper, KDD 2025, arXiv.

### Slide S0 — Nội dung (agenda)
- 5 mục: Vấn đề · Mô hình D-Tracker · Tìm tham số · Thực nghiệm · Demo.

## PHẦN I — VẤN ĐỀ

### Slide S1 — Chương 01: Vấn đề
### Slide 2 — Dữ liệu hoạt động xã hội (Social activity data)
- Lượt tìm kiếm, lượt xem, bài đăng phản ánh mối quan tâm; ba câu hỏi của nhà tiếp thị; Figure 1(a).
### Slide 3 — Dữ liệu là một tensor 3 chiều
- Keyword × location × time; cửa sổ 𝒳_c dài L_c; ví dụ Device.
### Slide 4 — Thách thức của bài toán
- Nhiều mẫu trộn lẫn, mẫu đổi theo thời gian, nhiều chiều và không có điểm dừng; các cách làm cũ thiếu gì.
### Slide 5 — Bài toán: stream forecasting
- Problem 1: input cửa sổ 𝒳_c, output động thái theo thời gian và dự báo L_f bước.
### Slide 6 — D-Tracker nhắm tới điều gì
- Interpretable, automatic, scalable.

## PHẦN II — MÔ HÌNH D-TRACKER

Mạch của chương: tổng quan (1) → gom nhóm → **cấu trúc Tucker (2) bằng hình** → tập trung vào W(core): lát cắt t, t+1 dẫn tới ý tưởng phản ứng–khuếch tán → ví dụ ngoài đời → công thức (3) → Definition 1 → f_θ sinh W(core) → chạy tiếp f_θ để có W(core) tương lai → vai trò của ×key W(key), ×loc W(loc) và pipeline dự báo → Definition 2 → tính diễn giải (công thức một điểm nằm ngay trong slide này). Seasonal: công thức (4) + giải thích bằng chữ → ba thành phần và hình chồng lấn → khôi phục một điểm → Definition 3. Outlier: hình tensor thưa + ví dụ. Cuối cùng: tổng hợp tham số, Definition 4, 5.

Màu dùng thống nhất trong mọi hình: W(core) xanh dương, W(key)/S(key) xanh lá, W(loc)/S(loc) cam, S(time) tím, outlier đỏ.

### Slide S2 — Chương 02: Mô hình D-Tracker
- Mục lục 2.1–2.7.
### Slide 7 — Ý tưởng tổng quan
- 𝒳_c ≈ X̂_d + X̂_s + X̂_o (1); chuỗi đồ chơi tách thành trend, seasonal, outlier.
### Slide 8 — Gom nhóm từ khóa và địa điểm
- 400 chuỗi → 6 chuỗi ẩn; “nhóm mềm”.
### Slide 9 — Phân rã Tucker: cấu trúc ba ma trận
- Chỉ có công thức (2) và hình TikZ: khối X̂_d (k×l×L_c) = khối W(core) (d_k×d_l×L_c) ×key W(key) (d_k×k) ×loc W(loc) (d_l×l). Dưới mỗi khối: ý nghĩa một dòng và kích thước của Device.
- **Lời nói:** giới thiệu tên và kích thước ba thành phần; chưa giải thích phép nhân, sẽ quay lại ở slide 16 (×key, ×loc).
### Slide 10 — Nhìn vào W(core): từ t sang t+1
- Giữ nguyên hình slide 9, làm mờ các phần khác, tô hai lát cắt của W(core) tại t và t+1. Bên dưới là hai lưới d_k×d_l (ví dụ 3×3): ô w_21(t+1) nhận mũi tên xanh lá từ chính nó (**phản ứng**) và mũi tên cam từ w_22(t), w_23(t) cùng hàng (**khuếch tán**).
### Slide 11 — Phản ứng và khuếch tán ngoài đời
- Bảng COVID-19 / iPhone; bản đồ lan truyền iPhone 2019–2021 (Figure 1(b)).
### Slide 12 — Phương trình phản ứng–khuếch tán (3)
- dw_ij/dt = a_ij w_ij + Σ_j′ d_ijj′ (w_ij′ − w_ij); ý nghĩa a_ij, d_ijj′; hình hai bình.
### Slide 13 — Definition 1
- Nguyên ý của paper: θ = {A, 𝒟}; f_θ(θ, w₀, L) sinh chuỗi W(core) ∈ ℝ^{d_k×d_l×L} dài L từ w₀ ∈ ℝ₊^{d_k×d_l}.
- Hình ba khối tham số: A (d_k×d_l), 𝒟 (mỗi nhóm từ khóa i một ma trận d_l×d_l), w₀ (d_k×d_l); bảng ý nghĩa a_ij, d_ijj′, w₀, L; số lượng cho Device.
### Slide 14 — f_θ dùng để làm gì? Sinh W(core) từ w₀
- Hình chuỗi lát cắt w₀ → w(1) → w(2) → … → w(L_c), mỗi mũi tên là một bước áp dụng (3); xếp lại thành khối W(core). Công thức W(core) = f_θ(θ, w₀, L_c).
- “Giống một mô phỏng: biết luật θ và điểm xuất phát w₀ là tính được mọi thời điểm sau.” Ghi chú: θ, w₀ được chọn để khớp dữ liệu (chương 3); bước rời rạc là minh họa.
### Slide 15 — Chạy tiếp f_θ: W(core) của tương lai
- Hình khối W(core) của cửa sổ (L_c bước, khớp dữ liệu) nối với khối nét đứt tương lai (L_f bước, dự báo); lát cắt w(t_c); hình hai chuỗi ẩn liền nét rồi nét đứt.
- W(core) tương lai = f_θ(θ, w(t_c), L_f): cùng θ, xuất phát từ trạng thái cuối cửa sổ.
### Slide 16 — Vì sao cần ×key W(key) và ×loc W(loc)? + pipeline dự báo
- Trái: tại mỗi t, W(key)ᵀ · W(core)(t) · W(loc) = X̂_d(t) (6 số ẩn → 400 số thật). Phải: đồ thị nhóm → từ khóa và nhóm vùng → nước (theo Figure 1(b), độ đậm minh họa).
- Dưới: **pipeline dự báo** θ, w(t_c) →f_θ→ W(core) tương lai →×key W(key) ×loc W(loc)→ X̂_d tương lai →+ seasonal→ dự báo. Ghi chú: W(key), W(loc) giữ nguyên trong một giai đoạn; paper không mô tả chi tiết cách kéo dài seasonal.
### Slide 17 — Definition 2
- θ_d = {W(key), W(loc), θ}; hình pipeline có ngoặc chỉ phần θ (Def. 1) và phần W(key), W(loc); dòng đếm tham số Device: 142 số (+6 của w₀) cho 41 600 giá trị.
### Slide 18 — Tính diễn giải của θ_d
- Dòng đầu: ô (u, v) của W(key)ᵀ W(core)(t) W(loc) là x̂_uv(t) = Σ_i Σ_j W(key)_iu W(loc)_jv w_ij(t) (slide khôi phục một điểm đã bỏ vì trùng với slide ×key/×loc). Lấy d/dt (W(key), W(loc) không đổi theo t) → công thức Interpretability của paper, có ngoặc “chiếu đa tuyến tính” và “hệ phản ứng–khuếch tán ẩn” (paper không đánh số).
- Hình: lưới đạo hàm ẩn (mũi tên lên/xuống, xanh lá = phản ứng, cam = khuếch tán) ⊙ lưới trọng số ≥ 0 → dX_uv/dt của “iPhone ở Brazil”. Ví dụ đọc: tăng vì lan truyền từ Group 1.
- Ý chính: trọng số không âm nên phép chiếu không đảo chiều quan hệ giữa các động thái ẩn.
### Slide 19 — Seasonal tensor: công thức và giải thích
- Công thức (4) trước, rồi giải thích bằng chữ: X̂_s là tổng của d_s mẫu mùa vụ; mỗi mẫu r gồm dòng r của S(time) (khi nào), S(key) (từ khóa nào), S(loc) (nước nào); mỗi chuỗi nhận một tỉ lệ khác nhau của từng mẫu rồi cộng chồng lên nhau. Ba thẻ kích thước.
### Slide 20 — Nhiều mẫu mùa vụ cộng chồng lên nhau
- Hàng trên: S(time) (hai đường: đỉnh mùa thu, đỉnh cuối năm), S(key) và S(loc) (heatmap, cột iPhone và Mỹ đóng khung).
- Hàng dưới: “iPhone ở Mỹ” = mẫu 1 × (0.8·0.7) + mẫu 2 × (0.3·0.8) = đường mùa vụ tổng. Ý chính: tensor mùa vụ được tạo từ vài chu kỳ chung cộng chồng lên nhau. Số liệu minh họa.
### Slide 21 — Khôi phục một điểm của seasonal tensor
- x̂^s_uv(t) = Σ_r S(key)_ru S(loc)_rv S(time)_rt, hình tích ba ô cho từng mẫu rồi cộng; hộp nối với slide 20 (cùng ví dụ iPhone ở Mỹ tại một tuần t).
### Slide 22 — Definition 3
- θ_s = {S(time), S(key), S(loc)}; hình khối X̂_s (k l L_c số) được dựng lại từ ba ma trận (d_s(L_c+k+l) số); Device, d_s=2: 324 số thay vì 41 600; d_s do MDL chọn.
### Slide 23 — Outlier tensor
- Hình khối X̂_o thưa; hình ví dụ chuỗi có đỉnh đột biến; vì sao phải tách; MDL quyết định.
### Slide 24 — Tổng hợp: vì sao có các tham số này
- Hình pipeline (1) → ba nhánh → Θ → dải giai đoạn Θ_1…Θ_N; Definition 4, 5.

## PHẦN III — TÌM THAM SỐ

### Slide S3 — Chương 03: Tìm tham số
### Slide 25 — Vòng lặp streaming
### Slide 26 — ModelEstimation: sửa từng nhóm, giữ cố định phần còn lại
### Slide 27 — MDL và ModelUpdate

## PHẦN IV — THỰC NGHIỆM

### Slide S4 — Chương 04: Thực nghiệm
### Slide 28 — Thiết lập thực nghiệm
### Slide 29 — Kết quả đầy đủ: Table 3
### Slide 30 — Q1: Độ chính xác (đọc bảng)
### Slide 31 — Q2: Tốc độ
### Slide 32 — Q3: Đọc được câu chuyện lan truyền
### Slide 33 — Ablation
### Slide 34 — Kết quả nhóm reproduce
### Slide 35 — Takeaways và hạn chế

### Slide 36 — Demo (slide chương 05)
### Slide 37 — Cảm ơn / Q&A

---

## APPENDIX (không tính giờ)

### Slide S5 — Phụ lục (slide chia chương)
### Slide A1 — Mode product & unfolding
### Slide A2 — Interpretability của θ_d
### Slide A3 — Cập nhật θ, w_0 (5)
### Slide A4 — Cập nhật W^(key), W^(loc) (6)(7)
### Slide A5 — Cập nhật S^(·) (8)(9)
### Slide A6 — Cost MDL đầy đủ (10)
### Slide A7 — Algorithm 2 (ModelEstimation)
### Slide A8 — ModelUpdate & RankUpdate

---

## 3. Những điểm nhóm cần chỉnh so với outline gốc (đã kiểm với paper)

1. **Chiều lan truyền:** d_ijj′ > 0 nghĩa là **w_ij′ lan sang w_ij** (từ vùng j′ sang vùng j), không phải j → j′. Và i, j là **nhóm ẩn** (latent keyword group, latent location group), không phải từ khóa/nước thật.
2. **𝓕 = {Θ_1, …, Θ_N}** là các mô hình của **N giai đoạn**, không phải mỗi observation.
3. **Sinh 𝓦^(core):** chạy ODE **L_c bước** (độ dài cửa sổ), không phải t_c bước đầu tiên.
4. **Ai dùng NTD, ai dùng CP-ALS:** W^(key), W^(loc) → cập nhật kiểu Nonnegative Tucker [24] (NTD còn dùng để khởi tạo); S^(·) → CP-ALS [25]; θ → Levenberg–Marquardt. Outlier → làm thưa theo MDL.
5. **“Chạy thuần CPU / không cần nhiều dữ liệu”:** paper nói *không phụ thuộc độ dài luồng*, *chỉ giữ cửa sổ gần nhất*, *nhanh hơn tới 8×*; **không** nói chạy thuần CPU (máy thí nghiệm có GPU). Slide sẽ nói đúng mức paper nói.
6. Paper có typo “d_l ≪ k” (ý là d_l ≪ l) — slide viết đúng.
7. Kích thước W^(key) ∈ ℝ₊^{d_k×k}, W^(loc) ∈ ℝ₊^{d_l×l}, 𝓦^(core) ∈ ℝ^{d_k×d_l×L_c}; 𝓓 ∈ ℝ₊^{d_k×d_l×d_l}.

---

## 4. Cách dựng LaTeX

- Xóa nội dung `parts/*.tex` cũ; giữ khung build (`Makefile`, `latexmkrc`, Overleaf zip workflow); lịch sử cũ vẫn còn trong git.
- Cấu trúc mới:
  ```
  parts/00_cover.tex          # slide 1, S0
  parts/01_problem.tex        # slide S1, 2–6
  parts/02_model.tex          # slide S2, 7–24 (macro vẽ \DTcube, \DTmat, \DTgrid, \DTtucker ở đầu file)
  parts/03_estimation.tex     # slide S3, 25–27
  parts/04_experiments.tex    # slide S4, 28–35
  parts/05_demo_qa.tex        # slide 36–37
  parts/99_appendix.tex       # S5, A1–A8 (\appendix, đánh số A1…)
  ```
- Hình khái niệm (tensor, Tucker, hai bình khuếch tán, vòng ALS, cân MDL) vẽ bằng **TikZ**; hình kết quả **cắt từ paper** (đã có trong `slides/paper_explore/figures/`), ghi nguồn dưới hình.
- Cập nhật `outline.md`, `README.md`, `sources/source_map.md`, `sources/figure_manifest.tsv`, `scripts/check_deck.py` cho đúng số slide mới.
- Build bằng tectonic, render từng trang ra PNG để tự kiểm tra tràn chữ/chồng hình trước khi gửi.

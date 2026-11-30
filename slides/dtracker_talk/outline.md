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
| 7 | Ý tưởng tổng quan (1) | II | 0:45 | 5:05 |
| 8 | Gom nhóm từ khóa và địa điểm | II | 0:40 | 5:45 |
| 9 | Phân rã Tucker: cấu trúc 3 ma trận (2) | II | 0:40 | 6:25 |
| 10 | Lát cắt W(core) tại t và t+1 | II | 0:50 | 7:15 |
| 11 | Phản ứng và khuếch tán ngoài đời | II | 0:40 | 7:55 |
| 12 | Phương trình phản ứng–khuếch tán (3) | II | 0:50 | 8:45 |
| 13 | Từ phương trình đến W(core) và dự báo | II | 0:30 | 9:15 |
| 14 | Vì sao cần ×key W(key), ×loc W(loc) | II | 0:50 | 10:05 |
| 15 | Tham số của trend tensor (Def. 1, 2) | II | 0:30 | 10:35 |
| 16 | Khôi phục một điểm của trend tensor | II | 0:40 | 11:15 |
| 17 | Seasonal tensor: công thức và cấu trúc (4) | II | 0:40 | 11:55 |
| 18 | Ba thành phần S(time), S(key), S(loc) | II | 0:40 | 12:35 |
| 19 | Khôi phục một điểm của seasonal + Def. 3 | II | 0:40 | 13:15 |
| 20 | Outlier tensor | II | 0:30 | 13:45 |
| 21 | Tổng hợp tham số (Def. 4, 5) | II | 0:40 | 14:25 |
| S3 | Chương 03 | III. Tìm tham số | 0:05 | 14:30 |
| 22 | Vòng lặp streaming | III | 0:40 | 15:10 |
| 23 | ModelEstimation | III | 0:50 | 16:00 |
| 24 | MDL và ModelUpdate | III | 0:50 | 16:50 |
| S4 | Chương 04 | IV. Thực nghiệm | 0:05 | 16:55 |
| 25 | Thiết lập thực nghiệm | IV | 0:30 | 17:25 |
| 26 | Kết quả đầy đủ: Table 3 | IV | 0:30 | 17:55 |
| 27 | Q1: đọc bảng | IV | 0:30 | 18:25 |
| 28 | Q2: tốc độ | IV | 0:30 | 18:55 |
| 29 | Q3: câu chuyện lan truyền | IV | 0:40 | 19:35 |
| 30 | Ablation | IV | 0:25 | 20:00 |
| 31 | Kết quả nhóm reproduce | IV | 0:40 | 20:40 |
| 32 | Takeaways và hạn chế | IV | 0:30 | 21:10 |
| 33 | **Demo** (slide chương 05) | — | 15:00 | 36:10 |
| 34 | Cảm ơn / Q&A | — | — | — |
| S5, A1–A8 | Phụ lục (không tính giờ) | — | — | — |

Phần paper ước lượng khoảng 21 phút. Chỗ cắt để về 20 phút: slide 11 chỉ nói ví dụ iPhone, slide 13 lướt nhanh (đã gói ý ở slide 12), slide 27 chỉ đọc hai hộp kết luận, slide 30 lướt nhanh.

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

Mạch của chương: tổng quan (1) → gom nhóm → **cấu trúc Tucker (2) bằng hình** → tập trung vào W(core): lát cắt t, t+1 dẫn tới ý tưởng phản ứng–khuếch tán → ví dụ ngoài đời → công thức (3) → vai trò của ×key W(key), ×loc W(loc) bằng hình → Definition 1, 2 → khôi phục một điểm. Seasonal: công thức (4) → từng thành phần → khôi phục một điểm → Definition 3. Outlier: hình tensor thưa + ví dụ. Cuối cùng: tổng hợp tham số, Definition 4, 5.

Màu dùng thống nhất trong mọi hình: W(core) xanh dương, W(key)/S(key) xanh lá, W(loc)/S(loc) cam, S(time) tím, outlier đỏ.

### Slide S2 — Chương 02: Mô hình D-Tracker
- Mục lục 2.1–2.7.
### Slide 7 — Ý tưởng tổng quan
- 𝒳_c ≈ X̂_d + X̂_s + X̂_o (1); chuỗi đồ chơi tách thành trend, seasonal, outlier.
### Slide 8 — Gom nhóm từ khóa và địa điểm
- 400 chuỗi → 6 chuỗi ẩn; “nhóm mềm”.
### Slide 9 — Phân rã Tucker: cấu trúc ba ma trận
- Chỉ có công thức (2) và hình TikZ: khối X̂_d (k×l×L_c) = khối W(core) (d_k×d_l×L_c) ×key W(key) (d_k×k) ×loc W(loc) (d_l×l). Dưới mỗi khối: ý nghĩa một dòng và kích thước của Device.
- **Lời nói:** giới thiệu tên và kích thước ba thành phần; chưa giải thích phép nhân, sẽ quay lại ở slide 14.
### Slide 10 — Nhìn vào W(core): từ t sang t+1
- Giữ nguyên hình slide 9, làm mờ các phần khác, tô hai lát cắt của W(core) tại t và t+1.
- Bên dưới: hai lưới d_k×d_l (ví dụ 3×3), hàng = nhóm từ khóa i, cột = nhóm vùng j. Ô w_21(t+1) nhận mũi tên xanh lá từ chính nó tại t (**phản ứng**) và mũi tên cam từ w_22(t), w_23(t) cùng hàng (**khuếch tán**).
- **Lời nói:** “w_21 ở tuần sau phụ thuộc vào chính nó và vào các vùng khác của cùng nhóm từ khóa.” Đây là cầu nối sang ý tưởng phản ứng–khuếch tán.
### Slide 11 — Phản ứng và khuếch tán ngoài đời
- Bảng COVID-19 / iPhone; bản đồ lan truyền iPhone 2019–2021 (Figure 1(b)).
### Slide 12 — Phương trình phản ứng–khuếch tán (3)
- dw_ij/dt = a_ij w_ij + Σ_j′ d_ijj′ (w_ij′ − w_ij); ý nghĩa a_ij, d_ijj′; hình hai bình.
### Slide 13 — Từ phương trình đến W(core) và dự báo
- Biết θ và w_0 → giải (3): L_c bước để khớp cửa sổ, chạy tiếp L_f bước để dự báo. (Definition đã chuyển sang slide 15.)
### Slide 14 — Vì sao cần ×key W(key) và ×loc W(loc)?
- Hình 1: tại mỗi t, W(key)ᵀ (k×d_k) · W(core)(t) (d_k×d_l) · W(loc) (d_l×l) = X̂_d(t) (k×l): nhân ma trận hai phía, 6 số ẩn → 400 số thật.
- Hình 2: đồ thị hai phía nhóm từ khóa → từ khóa và nhóm vùng → nước (liên kết theo Figure 1(b), độ đậm minh họa).
### Slide 15 — Tham số của trend tensor
- Hình pipeline θ={A,𝒟}, w_0 →(giải ODE (3))→ W(core) →(×key W(key) ×loc W(loc), (2))→ X̂_d; ngoặc Definition 1 và Definition 2.
- Hộp Definition 1 (θ, f_θ) và Definition 2 (θ_d).
### Slide 16 — Khôi phục một điểm của trend tensor
- x̂_uv(t) = Σ_i Σ_j W(key)_iu W(loc)_jv w_ij(t) (paper không đánh số).
- Hình: cột u của W(key) (iPhone) × cột v của W(loc) (Brazil) = lưới trọng số ⊙ lát cắt W(core) tại t → cộng hết → x̂_uv(t).
### Slide 17 — Seasonal tensor: công thức và cấu trúc
- Công thức (4) trước. Hình: X̂_s = mẫu 1 + mẫu 2 + … + mẫu d_s; mỗi mẫu là bộ ba thanh S(time), S(key), S(loc) (dạng rank-1). Ba thẻ kích thước d_s×L_c, d_s×k, d_s×l.
### Slide 18 — Ba thành phần: khi nào, từ khóa nào, ở đâu
- S(time): hai đường chu kỳ (đỉnh mùa thu, đỉnh cuối năm); S(key): heatmap mẫu × từ khóa; S(loc): heatmap mẫu × nước. Số liệu minh họa.
### Slide 19 — Khôi phục một điểm của seasonal tensor + Definition 3
- x̂^s_uv(t) = Σ_r S(key)_ru S(loc)_rv S(time)_rt; hình tích ba ô cho từng mẫu rồi cộng.
- Definition 3: θ_s; lưu d_s(L_c+k+l) số thay vì k l L_c (Device, d_s=2: 324 thay vì 41 600).
### Slide 20 — Outlier tensor
- Hình khối X̂_o với vài ô đỏ (thưa); hình ví dụ chuỗi có một tuần tăng đột biến đưa vào X̂_o; vì sao phải tách; MDL quyết định (chương 3).
### Slide 21 — Tổng hợp: vì sao có các tham số này
- Hình pipeline: (1) tách thành ba nhánh; Trend: θ → W(core) (3) + W(key), W(loc) (2) → θ_d; Seasonal: S(·) (4) → θ_s; Outlier: X̂_o; ngoặc Θ cho một giai đoạn; dải thời gian Θ_1, Θ_2, Θ_3, …, Θ_N.
- Definition 4 (Θ) và Definition 5 (𝓕).

## PHẦN III — TÌM THAM SỐ

### Slide S3 — Chương 03: Tìm tham số
### Slide 22 — Vòng lặp streaming
### Slide 23 — ModelEstimation: sửa từng nhóm, giữ cố định phần còn lại
### Slide 24 — MDL và ModelUpdate

## PHẦN IV — THỰC NGHIỆM

### Slide S4 — Chương 04: Thực nghiệm
### Slide 25 — Thiết lập thực nghiệm
### Slide 26 — Kết quả đầy đủ: Table 3
### Slide 27 — Q1: Độ chính xác (đọc bảng)
### Slide 28 — Q2: Tốc độ
### Slide 29 — Q3: Đọc được câu chuyện lan truyền
### Slide 30 — Ablation
### Slide 31 — Kết quả nhóm reproduce
### Slide 32 — Takeaways và hạn chế

### Slide 33 — Demo (slide chương 05)
### Slide 34 — Cảm ơn / Q&A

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
  parts/02_model.tex          # slide S2, 7–21 (macro vẽ \DTcube, \DTmat, \DTgrid, \DTtucker ở đầu file)
  parts/03_estimation.tex     # slide S3, 22–24
  parts/04_experiments.tex    # slide S4, 25–32
  parts/05_demo_qa.tex        # slide 33–34
  parts/99_appendix.tex       # S5, A1–A8 (\appendix, đánh số A1…)
  ```
- Hình khái niệm (tensor, Tucker, hai bình khuếch tán, vòng ALS, cân MDL) vẽ bằng **TikZ**; hình kết quả **cắt từ paper** (đã có trong `slides/paper_explore/figures/`), ghi nguồn dưới hình.
- Cập nhật `outline.md`, `README.md`, `sources/source_map.md`, `sources/figure_manifest.tsv`, `scripts/check_deck.py` cho đúng số slide mới.
- Build bằng tectonic, render từng trang ra PNG để tự kiểm tra tràn chữ/chồng hình trước khi gửi.

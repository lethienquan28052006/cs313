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

## 1. Danh sách slide (theo deck hiện tại)

Thời lượng không giới hạn theo quyết định của nhóm. Danh sách dưới đây sinh từ tiêu đề frame trong `parts/`.

## 2. Chi tiết từng slide

### Slide 1 — Cover
### Slide S0 — Nội dung
### Slide S1 — CHƯƠNG 1: Vấn đề
### Slide 2 — Dữ liệu hoạt động xã hội (Social activity data)
### Slide 3 — Dữ liệu là một tensor 3 chiều
### Slide 4 — Thách thức của bài toán
### Slide 5 — Mục tiêu của D-Tracker
### Slide 6 — Bài toán: stream forecasting
### Slide S2 — CHƯƠNG 2: Mô hình D-Tracker
### Slide 7 — Ý tưởng tổng quan
### Slide 8 — Gom nhóm từ khóa và địa điểm
### Slide 9 — Phân rã Tucker: $\mathcal W^{(\mathrm{core})}$, $W^{(\mathrm{key})}$, $W^{(\mathrm{loc})}$
### Slide 10 — Cập nhật $\mathcal W^{(\mathrm{core})}$: từ thời điểm $t$ sang $t+1$
### Slide 11 — Phản ứng và khuếch tán ngoài đời
### Slide 12 — Diễn giải phản ứng và khuếch tán
### Slide 13 — Definition 1: tham số của hệ phản ứng--khuếch tán
### Slide 14 — Sinh $\mathcal W^{(\mathrm{core})}$ từ $w_0$
### Slide 15 — Chạy tiếp $f_\theta$: $\mathcal W^{(\mathrm{core})}$ của tương lai
### Slide 16 — Vì sao cần $\times_{\mathrm{key}}W^{(\mathrm{key})}$ và $\times_{\mathrm{loc}}W^{(\mathrm{loc})}$?
### Slide 17 — Definition 2: tham số của trend tensor
### Slide 18 — Seasonal tensor
### Slide 19 — Ví dụ
### Slide 20 — Definition 3: tham số của seasonal tensor
### Slide 21 — Outlier tensor: điểm bất thường
### Slide 22 — Tổng hợp tham số của Dtracker
### Slide S3 — CHƯƠNG 3: Tìm tham số
### Slide 23 — Cần ước lượng những gì?
### Slide 24 — Vòng lặp streaming
### Slide 25 — ModelEstimation
### Slide 26 — Cập nhật $\theta_d$ (1/2): hệ phản ứng--khuếch tán $\theta$ và $w_0$
### Slide 27 — Cập nhật $\theta_d$ (2/2): $W^{(\mathrm{key})}$ và $W^{(\mathrm{loc})}$
### Slide 28 — Cập nhật $\theta_s$: $S^{(\mathrm{time})}$, $S^{(\mathrm{key})}$, $S^{(\mathrm{loc})}$
### Slide 29 — Vấn đề: còn 3 câu hỏi ALS chưa trả lời
- Ba quyết định ALS không tự trả lời: outlier, d_k/d_l/d_s, thời điểm đổi mô hình; đặt tay thì lỗi thời, chỉ nhìn sai số thì học vẹt; cần một thước đo duy nhất.
### Slide 30 — MDL: gửi dữ liệu sao cho tốn ít bit nhất
- Câu chuyện gửi tin nhắn: cách 1 gửi bảng thô (rất nhiều bit), cách 2 gửi quy luật + sai lệch nhỏ (ít bit); công thức (10) đọc bằng lời; nguyên lý MDL.
### Slide 31 — Sự đánh đổi: không đơn giản quá, không học vẹt
- Biểu đồ ba cột; quá đơn giản (sai số phình to) vs học vẹt (quy luật dài dằng dặc); thuật toán tự dò điểm cân bằng vàng.
### Slide 32 — Chi phí lưu mô hình $\langle\mathcal F\rangle$: dung lượng file tham số
- Θ gồm 3 mảnh ghép; công thức mẫu ⟨W(key)⟩ chú thích từng phần (hàng, cột, giá trị, tiêu đề); hình một ô khác 0; bảng bit tọa độ; khuôn chung.
### Slide 33 — Chi phí lưu sai số $\langle\mathcal X\mid\mathcal F\rangle$: đoán càng trúng, càng ít bit
- Sai số = x − x̂_d − x̂_s − x̂_o; Gaussian: gần 0 mã Huffman ngắn, xa bị phạt nhiều bit; tóm lại: bài toán kinh tế, hóa đơn bit rẻ nhất.
### Slide 34 — Một hóa đơn, ba quyết định
- Áp MDL vào 3 câu hỏi: outlier (bit phải trả vs bit tiết kiệm), RankUpdate (±1), ModelUpdate (so tổng bit); kết luận: không cần hyperparameter.
### Slide 35 — Pipeline tổng của D-Tracker
### Slide S4 — CHƯƠNG 4: Thực nghiệm
### Slide 36 — Thiết lập thực nghiệm
### Slide 37 — Kết quả đầy đủ
### Slide 38 — Tốc độ
### Slide 39 — Đọc được câu chuyện lan truyền
### Slide 40 — Ablation: thành phần nào có ích?
### Slide 41 — Kết quả nhóm reproduce
### Slide 42 — Ưu điểm và hạn chế
### Slide 43 — CHƯƠNG 5: Demo
### Slide 44 — Nền tảng demo: D-Tracker chạy trên dữ liệu thật
### Slide 45 — Demo 1 · Mức quan tâm dịch bệnh toàn cầu
### Slide 46 — MDL tự phát hiện thời điểm COVID-19
### Slide 47 — Mô hình đọc ra gì? Regime cuối (05/2023 $\rightarrow$ nay)
### Slide 48 — Đánh giá: D-Tracker so với baseline của paper
### Slide 49 — Demo 2 · Chất lượng không khí 63 tỉnh Việt Nam
### Slide 50 — Cảm ơn / Q&A
### Slide S5 — PHỤ LỤC: Chi tiết toán học
### Slide A1 — A1. Mode product và unfolding
### Slide A2 — A2. Algorithm 2 --- ModelEstimation
### Slide A3 — A3. ModelUpdate và RankUpdate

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
  parts/02_model.tex          # slide S2, 7–22 (macro vẽ \DTcube, \DTmat, \DTgrid, \DTtucker ở đầu file)
  parts/03_estimation.tex     # slide S3, 23–35
  parts/04_experiments.tex    # slide S4, 36–42
  parts/05_demo_qa.tex        # slide 43–50
  parts/99_appendix.tex       # S5, A1–A3 (\appendix, đánh số A1…)
  ```
- Hình khái niệm (tensor, Tucker, hai bình khuếch tán, vòng ALS, cân MDL) vẽ bằng **TikZ**; hình kết quả **cắt từ paper** (đã có trong `docs/paper_explore/figures/`), ghi nguồn dưới hình.
- Cập nhật `outline.md`, `README.md`, `sources/source_map.md`, `sources/figure_manifest.tsv`, `scripts/check_deck.py` cho đúng số slide mới.
- Build bằng tectonic, render từng trang ra PNG để tự kiểm tra tràn chữ/chồng hình trước khi gửi.

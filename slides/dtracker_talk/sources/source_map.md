# D-Tracker talk — source map

Bảng đối chiếu từng slide với paper. Mọi số liệu trên slide đều lấy từ paper. Ví dụ minh họa do nhóm tự đặt được ghi rõ ngay trên slide.

- Paper: Higashiguchi, Matsubara, Kawabata, Murayama, Sakurai. *D-Tracker: Modeling Interest Diffusion in Social Activity Tensor Data Streams*. KDD 2025. arXiv:2505.00242v1. DOI `10.1145/3690624.3709192`.
- Bản PDF trong repo: `slides/paper_explore/sources/paper.pdf` (SHA-256 `8f3d301da12cbd17ec19cfcd6cb666654ded0fef06f57054826abf887ef9f715`).
- Code gốc: `https://github.com/Higashiguchi-Shingo/D-Tracker`.

## Slide → paper

| Slide | Nội dung | Nguồn trong paper | Ghi chú |
|---|---|---|---|
| 2 | Social activity data, 3 câu hỏi của nhà tiếp thị | §1 đoạn 1; Figure 1(a) | |
| 3 | Tensor $k\times l\times t_c$, cửa sổ $\mathcal X_c$ | §3.1, Table 2, Table 4 | Device: (676, 8, 50); $L_c=104$ (§5 Q1) |
| 4 | Thách thức của bài toán | §1 (a)(b)(c); Table 1 | |
| 5 | Problem 1 | §3.1 | |
| 6 | Interpretable / automatic / scalable | Abstract; §1 | |
| 7 | $\mathcal X_c\approx\widehat{\mathcal X}_d+\widehat{\mathcal X}_s+\widehat{\mathcal X}_o$ | §3.3, Eq. (1), Figure 2 | Chuỗi đồ chơi là hình minh họa |
| 8 | Gom nhóm, $d_k\ll k$, $d_l\ll l$ | §3.3 trước Eq. (2); Figure 1(b) ($d_k=3$, $d_l=2$) | Paper có typo “$d_l\ll k$” |
| 9 | Cấu trúc Tucker, kích thước ba thành phần | Eq. (2); Figure 2 | Kích thước Device từ Table 4 và Figure 1(b) |
| 10 | Lát cắt $\mathcal W^{(\mathrm{core})}$ tại $t$, $t+1$ | Eq. (3) (dẫn dắt) | Lưới $3\times3$ là minh họa của nhóm |
| 11 | Ví dụ COVID / iPhone | §3.2 (giả định cao → thấp); §1.1 và Figure 1(b) (iPhone 2019–2021) | Ví dụ COVID là minh họa của nhóm |
| 12 | Phương trình phản ứng–khuếch tán | §3.2, Eq. (3), các bullet $a_{ij}$, $d_{ijj'}$ | $d_{ijj'}>0$: $w_{ij'}$ lan sang $w_{ij}$ |
| 13 | Definition 1 | Def. 1 | Kích thước $A$, $\mathcal D$, $w_0$ theo §3.3 |
| 14 | $f_\theta$ sinh $\mathcal W^{(\mathrm{core})}$ từ $w_0$ | Def. 1; Eq. (3) | Bước rời rạc trên hình là minh họa; paper không nêu phương pháp giải số |
| 15 | $\mathcal W^{(\mathrm{core})}$ tương lai | Def. 1; Algorithm 1 (Forecast) | Xuất phát từ $w(t_c)$ là cách nhóm trình bày việc chạy tiếp hệ |
| 16 | $\times_{\mathrm{key}}$, $\times_{\mathrm{loc}}$; pipeline dự báo | Eq. (2); Figure 1(b); Algorithm 1 | Độ đậm liên kết là minh họa; paper không mô tả chi tiết cách kéo dài seasonal |
| 17 | Definition 2 | Def. 2 | Số tham số Device tính từ $d_k=3$, $d_l=2$, $k=8$, $l=50$ |
| 18 | Tính diễn giải của $\theta_d$ | Đoạn “Interpretability of $\theta_d$” sau Def. 2 | Paper không đánh số; hình và ví dụ đọc là minh họa của nhóm |
| 19 | Seasonal tensor: công thức và giải thích | Eq. (4) | “Chu kỳ” là cách diễn giải của nhóm; paper gọi là seasonal pattern |
| 20 | Chồng lấn các mẫu mùa vụ | Eq. (4) | Đường cong và tỉ lệ (0.8, 0.7, 0.3, 0.8) là minh họa |
| 21 | Khôi phục $\hat x^s_{uv}(t)$ | Eq. (4) viết theo từng phần tử | Paper không đánh số công thức này |
| 22 | Definition 3 | Def. 3 | Số lượng lưu trữ tính từ Table 4 và $d_s=2$ |
| 23 | Outlier thưa | §3.3 (outlier tensor), §4.1.3 | Chuỗi có đỉnh là minh họa |
| 24 | Def. 4–5, đổi mô hình | Def. 4–5 | |
| 25 | Cần ước lượng những gì | §4 đoạn mở đầu; Def. 4–5 | |
| 26 | Algorithm 1 | §4, Algorithm 1 | |
| 27 | ALS, Lemma 1 | §4.1, Algorithm 2, Lemma 1 | |
| 28 | Cập nhật $\theta$, $w_0$ | §4.1.1, Eq. (5), footnote 1 (Levenberg–Marquardt) | Đường hội tụ là minh họa |
| 29 | Cập nhật $W^{(\mathrm{key})}$, $W^{(\mathrm{loc})}$ | §4.1.1, Eq. (6)(7); [24] Kim & Choi, CVPR 2007 | Công thức (6) ghi đúng như paper: $P=\max(\epsilon, X_d\cdot G)$; ví dụ 0.40 × 1.5 là minh họa |
| 30 | Cập nhật $\theta_s$ | §4.1.2, Eq. (8)(9); [25] Kolda & Bader, SIAM Review 2009 | Ký hiệu $\otimes$ là Hadamard theo paper |
| 31 | MDL | §4.2, Eq. (10) | Biểu đồ cột là minh họa |
| 32 | Outlier bằng MDL | §4.1.3; §4.2 ($\langle\widehat{\mathcal X}_o\rangle$, data encoding cost) | Chuỗi phần dư và độ dài thanh là minh họa |
| 33 | ModelUpdate, RankUpdate | §4.3; Appendix B.1 (grid search) | |
| 34 | Pipeline tổng | Algorithm 1–4 | |
| 35 | Dataset, $L_c$, $L_f$, baseline, metric | §5; Table 4; Appendix B.1 | |
| 36 | Table 3 đầy đủ | Table 3; Appendix B.1 | Script kiểm tra 18/18 dòng |
| 37 | Table 3 rút gọn; “tới 57%” | Table 3; §1 | 57% = Covid-19, $L_f=7$: 1 − 0.47/1.10 |
| 38 | Scalability, “tới 8.0×” | Figure 4; §5 Q2; §1 | |
| 39 | Diễn giải Device; pandas | §1.1, Figure 1(b); §5 Q3, Figure 5 | |
| 40 | Ablation | Figure 3; §5 “Ablation study” | |
| 41 | Kết quả nhóm reproduce | Cột Paper: Table 3 (D-Tracker, $L_f$ giữa) | Cột Nhóm là kết quả nhóm chạy lại |
| 42 | Takeaways; hạn chế | §6 | Hạn chế là nhận xét của nhóm |
| A1–A4 | Mode product; cost MDL đầy đủ; Algorithm 2–4 | Eq. (2), (10); §4.2; Appendix A.2–A.4 | |

## Đối chiếu tự động Table 3

Bảng ở slide 36, 37 và cột Paper ở slide 41 được so với text trích từ `paper.pdf` (`pdftotext`). Thứ tự cột của paper: D-Tracker, DISMO, FluxCube, PatchTST, Autoformer, DeepAR, LaST, CoST; mỗi phương pháp có MAE ×3 rồi RMSE ×3. Kết quả: 18/18 dòng khớp. Ô tô đậm đúng là giá trị nhỏ nhất theo từng metric, và D-Tracker có MAE nhỏ nhất ở cả 18 dòng.

## Đánh số công thức

Số "(n)" canh phải trên slide lấy đúng theo paper (đã kiểm bằng cách render trang 4–6 của PDF): (1) slide 7, (2) slide 9, (3) slide 12, (4) slide 19, (5) slide 28, (6)(7) slide 29, (8)(9) slide 30, (10) slide 31. Các công thức paper không đánh số (dạng tổng quát của phản ứng–khuếch tán ở §3.2, công thức diễn giải sau Def. 2, các biểu thức cost chi tiết ở §4.2) và các công thức do nhóm viết thêm (ví dụ $\hat x_{uv}(t)$ và công thức diễn giải ở slide 18, $\hat x^s_{uv}(t)$ ở slide 21) để không số.

## Hình

Xem `figure_manifest.tsv`.

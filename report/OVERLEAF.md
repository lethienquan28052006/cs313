# Upload report D-Tracker lên Overleaf

## Cách dùng

1. Overleaf → **New Project → Upload Project**, chọn `dtracker_report_overleaf.zip`.
2. **Menu → Compiler** chọn **pdfLaTeX** (không dùng XeLaTeX: template dùng `inputenc` + bảng mã T5 cho tiếng Việt).
3. Main document: `main.tex`.
4. Bấm **Recompile**.

Kết quả mong đợi: **5 trang** = 1 trang thông tin đồ án + mục lục, 4 trang thân hai cột (Abstract → Task Assignment → References).

## Cấu trúc ZIP

```text
main.tex          # IEEEtran, trang thông tin, abstract, \input các section
references.bib    # D-Tracker và các nguồn paper trích (NTD, CP-ALS, LM, MDL, baseline)
sections/         # 01_introduction ... 06_tasks
images/           # logo UIT, hình lan truyền iPhone (cắt từ Figure 1(b), CC BY 4.0)
latexmkrc         # chọn pdfLaTeX
OVERLEAF.md       # hướng dẫn này
```

## Những chỗ nhóm cần tự điền

Các ô `\pending{...}` hiện màu xanh trong PDF:

- `main.tex`: ngày nộp.
- `sections/04_experiments.tex`: môi trường chạy, thời gian chạy, cấu hình, khác biệt so với paper; hai đoạn Demo (Trường Giang, GTA VI).
- `sections/05_conclusion.tex`: hướng tiếp theo.
- `sections/06_tasks.tex`: cột "Công việc" trong bảng phân công (bảng không dùng `\pending`, chỉ để trống).

## Quy ước

- Mục "Results from the Original Paper" chỉ chứa số của paper; "Our Reproduction" chỉ chứa số nhóm chạy được.
- Hình 1 và Hình 2 vẽ bằng TikZ; muốn sửa màu, xem các `\definecolor` trong `main.tex`.

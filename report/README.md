# D-Tracker — report đồ án CS313

Report tiếng Việt (giữ thuật ngữ tiếng Anh), khung IEEEtran hai cột theo template của nhóm. Nội dung lấy từ bộ slide ở `../slides/` và paper gốc.

## Layout

- Trang 1: thông tin đồ án (môn, giảng viên, Group 3, 6 thành viên, paper) và mục lục, một cột.
- Trang 2–5: Abstract, Introduction, Problem Setup, Method (Tucker, phản ứng–khuếch tán, seasonal, outlier, ALS, MDL), Experiments (setup, kết quả paper, reproduce của nhóm, demo), Conclusion, Task Assignment, References.
- Hình 1 (Tucker + lát cắt t, t+1) và Hình 2 (pipeline tổng) vẽ bằng TikZ; Hình 3 cắt từ Figure 1(b) của paper.
- Công thức (1)–(10) đánh số giống paper.

## Cấu trúc

```text
main.tex                      # trang thông tin, abstract, \input các section
sections/01_introduction.tex
sections/02_problem_setup.tex
sections/03_method.tex        # Hình 1, Hình 2 (TikZ)
sections/04_experiments.tex   # Bảng I–III, Hình 3, reproduction, demo
sections/05_conclusion.tex
sections/06_tasks.tex         # bảng phân công (nhóm tự điền)
references.bib
images/
```

Các ô cần tự điền: xem `OVERLEAF.md`.

## Build local

```bash
cd report
make all           # PDF + Overleaf ZIP
make check         # unit test + kiểm tra cấu trúc, số trang ≤ 6
make pdf           # chỉ build dtracker_report.pdf
make overleaf-zip  # chỉ tạo dtracker_report_overleaf.zip
make clean         # xóa build/, PDF và ZIP đã tạo
```

Checker yêu cầu đủ section, ngăn `titlepage`, giữ hai subsection Original Paper/Our Reproduction và kiểm tra PDF ≤ 6 trang. `make clean` không xóa source.

Makefile dùng `latexmk -pdf` (pdfLaTeX, giống Overleaf) nếu máy có TeX Live; nếu không thì dùng Tectonic tại `report/.tools/tectonic` (bản 0.17.0 đã được cài cục bộ), sau đó binary trên `PATH`, cuối cùng `../docs/paper_explore/.tools/tectonic`. Bản local 0.17.0 tránh BibTeX rerun bug `tectonic#1150`; thư mục `.tools/` và `build/` không được đưa vào Overleaf ZIP hay cố ý commit binary.

## Lưu ý tương thích

- `references.bib` dùng BibTeX + `IEEEtran.bst`; không cần Biber/biblatex.
- Với Tectonic XeTeX, có thể xuất hiện notices `inputenc package ignored` và font-shape substitution `TU/ptm`. Đây là ghi chú riêng của engine khi dùng `inputenc`/T5; không phải missing glyph hay layout error. Overleaf sẽ dùng pdfLaTeX.

Xem `OVERLEAF.md` để upload trực tiếp.

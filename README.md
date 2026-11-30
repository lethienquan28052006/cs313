# CS313 – Final Project: D-Tracker (KDD 2025)

Nhóm 7 người tái hiện (reimplement) paper:

> **D-Tracker: Modeling Interest Diffusion in Social Activity Tensor Data Streams**
> Shingo Higashiguchi, Yasuko Matsubara, Koki Kawabata, Taichi Murayama, Yasushi Sakurai — KDD '25, Toronto.
> Paper: https://arxiv.org/abs/2505.00242 · DOI: 10.1145/3690624.3709192 · Code gốc: https://github.com/Higashiguchi-Shingo/D-Tracker

## Chạy demo (một lệnh)

```bash
./run.sh            # cần Python >= 3.10; tự tạo .venv, cài thư viện, cập nhật dữ liệu, mở http://localhost:8000
```

- **Demo chính, không khí theo giờ, 63 tỉnh**: dữ liệu thật từ Open-Meteo gồm PM2.5, PM10, NO₂, O₃, CO, SO₂. Cửa sổ 14 ngày, dự báo 48 giờ, chu kỳ ngày–đêm 24h. Bấm **"Cập nhật dữ liệu"** để tải các giờ còn thiếu, sau đó stream D-Tracker chạy tiếp.
- **Không khí theo ngày, 63 tỉnh**: trung bình ngày từ 08/2022, dùng để xem xu hướng và các regime dài hạn. Bộ này lấy từ cùng một lần tải với bộ theo giờ.
- **Không khí theo tuần, 63 tỉnh (REPLAY)**: snapshot `vn_air` gồm 224 tuần × 5 chất từ CAMS/Open-Meteo, cửa sổ 2 năm và dự báo 13 tuần. Bản này không có SO₂ và không tự tải dữ liệu mới.
- **Thiết bị (dataset gốc của tác giả)**: Google Trends 678 tuần × 8 thiết bị × 48 quốc gia, 2010–2022, REPLAY. Giữ nguyên cách cộng duplicate keys của upstream và hỗ trợ dự báo 13/26/39 tuần như paper.
- **Thư viện Python (dataset gốc của tác giả)**: Google Trends 678 tuần × 7 thư viện × 48 quốc gia, 2010–2022, REPLAY với horizon 13/26/39 tuần.
- **Lập trình (dataset gốc của tác giả)**: Google Trends 678 tuần × 9 ngôn ngữ/công nghệ × 48 quốc gia, 2010–2022, REPLAY với horizon 13/26/39 tuần.
- **Crypto Narrative Radar**: Binance Spot công khai, 15 coin × giá cuối/quote volume/số giao dịch × mốc 5 phút; nhóm chủ đề và nhóm Wloc tự học, xu hướng giá thật và lan truyền tín hiệu mô hình; không gợi ý mua/bán.
- **COVID-19, 48 quốc gia (dataset của paper)**: ca mắc và tử vong mới mỗi ngày giai đoạn 2020–2022. Dữ liệu tải lại từ nguồn gốc Google COVID-19 Open Data (CC BY 4.0), khớp 99,95% với file của tác giả, cấu hình như paper (cửa sổ 56 ngày, dự báo 7/14/21 ngày). Demo này chỉ phát lại dữ liệu lịch sử.
- **Demo phụ, mức quan tâm mua sắm**: Google Trends theo tuần, phát lại dữ liệu lịch sử.
- **Mức quan tâm dịch bệnh, 48 quốc gia** (`?ds=disease`): Google Trends theo tuần, truy vấn theo *topic* nên mọi ngôn ngữ cùng đếm cho một bệnh. Tensor 9 bệnh (cúm, sốt xuất huyết, sởi, mpox, thủy đậu, ho gà, norovirus, tay chân miệng, RSV) × 48 quốc gia của paper × tuần từ 06/2017, đúng dạng từ khóa × địa điểm × thời gian của paper. Có màn hình **Đánh giá** với baseline và ablation. Tải lại: `python -m data_sources.disease_trends --refresh-latest` (cần `requirements-dev.txt`).
- Kết quả stream được lưu trong `data/processed/state/`. Lần chạy sau chỉ tính thêm các bước mới.
- Biến môi trường: `PORT=8080`, `SKIP_FETCH=1` (không gọi mạng, mặc định tắt cả updater crypto), `CRYPTO_AUTO=0/1` (bật/tắt updater 5 phút của crypto), `NO_BROWSER=1`.
- Chi tiết: `web/README.md` (demo) và `dtracker/README.md` (thuật toán, khác biệt so với paper).

### Chia sẻ link công khai cho nhóm

```bash
./share.sh          # chạy demo nếu chưa chạy + mở Cloudflare quick tunnel, in ra link https://….trycloudflare.com/?ds=disease
```

- Cần `cloudflared` (script in hướng dẫn cài nếu chưa có). Không cần tài khoản Cloudflare.
- Link chỉ sống khi máy bạn bật và `./share.sh` còn chạy; mỗi lần chạy ra một link mới.
- Muốn tên miền cố định như `cs313.lethienquan.site` thì cần một tên miền đã gắn vào Cloudflare và một *named tunnel* (`cloudflared tunnel login`, `cloudflared tunnel create cs313`, `cloudflared tunnel route dns cs313 <tên-miền>`, `cloudflared tunnel run --url http://127.0.0.1:8000 cs313`).

## Sản phẩm cần nộp

| Sản phẩm | Yêu cầu | Nằm ở đâu |
|---|---|---|
| Implement lại phương pháp | Tự cài đặt, so sánh với code gốc | `dtracker/`, `experiments/` |
| Demo | Trường Giang (VN, theo tỉnh) và GTA VI (quốc tế, theo quốc gia) | `demos/` |
| Thuyết trình | 30–35 phút: problem, method, experiments, key findings | Slides làm ngoài repo; dàn ý, script, hình ở `slides/` |
| Report | 4 trang, tiếng Anh, LaTeX: intro, problem setup, method, experiments, conclusion, tasks của từng thành viên | `report/` |

## Cấu trúc repo và người phụ trách

```
cs313/
├── README.md            # file này
├── CONTRIBUTING.md      # quy trình git, đặt tên branch, PR
├── .github/             # CODEOWNERS, template PR và issue
├── docs/                # tài liệu chung: ghi chú paper, hợp đồng dữ liệu/API, biên bản họp
├── third_party/         # hướng dẫn lấy code gốc của tác giả (không copy vào repo)
├── dtracker/            # #3 + #4 – bản tự cài đặt D-Tracker
├── experiments/         # #4 – tái hiện thí nghiệm của paper, so sánh với code gốc
├── data/                # #5 + #6 – quy ước dữ liệu, nguồn, cách tải
├── demos/               # #5 Trường Giang, #6 GTA VI, phần dùng chung
├── report/              # #7 – report LaTeX 4 trang
├── slides/              # #1 + #2 – dàn ý, script, hình cho slides
└── tests/               # #3 + #4 – kiểm tra tự động
```

Mỗi thư mục có `README.md` riêng mô tả mục tiêu, người phụ trách, việc cần làm và đầu ra.

## Thành viên

| # | Vai trò | Thành viên | GitHub | Thư mục |
|---|---|---|---|---|
| 1 | Thuyết trình A – Problem + Method | _TBD_ | _TBD_ | `slides/` |
| 2 | Thuyết trình B – Experiments + Demo + Findings | _TBD_ | _TBD_ | `slides/` |
| 3 | Reproduce 1 – Mô hình lõi | _TBD_ | _TBD_ | `dtracker/` |
| 4 | Reproduce 2 – Streaming + thí nghiệm | _TBD_ | _TBD_ | `dtracker/`, `experiments/` |
| 5 | Demo Trường Giang | _TBD_ | _TBD_ | `demos/truong-giang/`, `demos/common/` |
| 6 | Demo GTA VI | _TBD_ | _TBD_ | `demos/gta6/`, `demos/common/` |
| 7 | Report | _TBD_ | _TBD_ | `report/` |

Khi có username, điền vào bảng trên và vào `.github/CODEOWNERS`.

## Thứ tự phụ thuộc

```
docs/interfaces.md (chốt ngày đầu)
        │
        ├──> dtracker/ (#3, #4) ──> experiments/ (#4) ──┐
        │                                              ├──> slides/ (#1, #2), report/ (#7)
        └──> data/ + demos/common/ (#5, #6) ──> demos/ ┘
```

Demo không phải chờ bản tự cài đặt xong: trong lúc chờ, demo chạy bằng code gốc (xem `third_party/`), vì cả hai dùng chung một định dạng dữ liệu.

## Bắt đầu

1. Đọc `CONTRIBUTING.md`.
2. Đọc `docs/paper_notes.md` và `docs/interfaces.md`.
3. Nhận issue của mình trên GitHub Project board, tạo branch, làm trong thư mục của mình.

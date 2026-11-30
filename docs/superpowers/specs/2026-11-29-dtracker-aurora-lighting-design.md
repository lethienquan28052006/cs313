# Thiết kế: D-Tracker — Aurora Lighting

> Ngày: 2026-11-29 · Phạm vi: redesign frontend demo hiện tại · Người dùng đã chọn hướng **Aurora sáng**

## 1. Mục đích và lý do

Demo D-Tracker đã có dữ liệu, biểu đồ, bản đồ, playback và các chức năng cập nhật/phát lại hoạt động tốt. Vấn đề nằm ở trải nghiệm trình diễn: giao diện giống dashboard admin, chữ nhỏ và nhiều, các card có sức nặng thị giác ngang nhau, chưa có một trung tâm hình ảnh đủ ấn tượng.

Bản redesign cần khiến người xem lần đầu **nhìn là hiểu demo đang dự báo điều gì, ở đâu, và kết quả ra sao**, đồng thời tạo cảm giác “wow” ngay ở màn hình đầu tiên. Hiệu ứng ánh sáng phải làm nổi bật dữ liệu, không che hay làm sai dữ liệu.

Đối tượng chính là người xem bài thuyết trình CS313; người điều khiển demo cần thao tác nhanh, còn khán giả cần đọc được các ý chính từ khoảng cách xa.

## 2. Mục tiêu

- Một hero visual rõ ràng: **bản đồ + con số dự báo + nút play stream** là trung tâm của trang Tổng quan.
- Phong cách **Aurora sáng**: nền trắng ngà/xanh rất nhạt, luồng sáng cyan–violet–lime, card glass có độ tương phản tốt, typography lớn và ít chữ.
- Mỗi vùng trên màn hình chỉ giữ tiêu đề ngắn, con số quan trọng và tối đa một câu nhận định ngắn.
- Ba tab trở thành ba chương dễ nhớ: **Tổng quan → Bên trong mô hình → Lan truyền**.
- Giữ đầy đủ khả năng khám phá kỹ thuật; phần giải thích dài chuyển vào nội dung mở rộng theo yêu cầu, không xóa kiến thức.
- Desktop 1440×900 có màn hình đầu tiên đủ đẹp để trình chiếu; 1280×800 và mobile 390×844 không vỡ bố cục.
- Motion có chủ đích, nhẹ, không vòng lặp JavaScript liên tục; tôn trọng `prefers-reduced-motion`.

## 3. Ngoài phạm vi và điều làm thất bại

### Ngoài phạm vi

- Không thay thuật toán, API, dataset, giá trị tính toán hay cách stream.
- Không chuyển sang React/Vite, không thêm framework CSS hay dependency frontend mới.
- Không thêm ảnh stock/ảnh AI làm nền; ánh sáng được tạo bằng CSS và chính Plotly để giao diện sắc nét, nhẹ và chạy offline.
- Không xây landing page tách rời khỏi demo, không thêm đăng nhập hay chức năng mới ngoài trải nghiệm trình bày.
- Không thay đổi các file dữ liệu đang có thay đổi sẵn trong working tree.

### Anti-goals

- “Wow” bằng neon/glow dày đặc làm giảm khả năng đọc.
- Glassmorphism trong suốt quá mức khiến biểu đồ và nền ánh sáng trộn vào nhau.
- Animation chạy liên tục, parallax hoặc hiệu ứng con trỏ gây chói, chậm hoặc khó thao tác.
- Cắt mất nhãn nguồn, trạng thái live/replay hoặc lưu ý dữ liệu mô hình hóa chỉ để giảm chữ.
- Chỉ đẹp ở ảnh chụp nhưng bản đồ, chọn địa điểm, đổi dataset/horizon, tabs, refresh hoặc playback bị hỏng.

## 4. Ràng buộc

- Frontend hiện tại là `web/static/index.html`, `style.css`, `app.js` thuần + Plotly local, không có build step. Tiếp tục kiến trúc này.
- Giữ API hiện tại và khả năng chạy server bằng `.venv/bin/python -m uvicorn web.server:app`.
- Giữ nhãn rõ **dữ liệu trực tiếp** hoặc **phát lại lịch sử** tùy dataset. Không được biến dữ liệu lịch sử thành live.
- Nguồn Open-Meteo và lưu ý “dữ liệu mô hình hóa, không phải số đo trạm” phải còn truy cập được; câu diễn giải không suy diễn nguyên nhân.
- Tương phản chữ/nền tối thiểu WCAG AA; focus bàn phím nhìn thấy rõ; thao tác không chỉ phụ thuộc hover.
- Ưu tiên dùng lại ID và state logic trong `app.js` để giảm thay đổi; nếu đổi cấu trúc DOM phải cập nhật mọi selector liên quan.
- Không cài dependency toàn cục. Không commit/push nếu chưa được người dùng yêu cầu.

## 5. Các phương án đã cân nhắc

1. **Aurora sáng — đã chọn.** Nền sáng ấm/lạnh pha nhau, ánh sáng cyan–violet–lime, chữ navy rất đậm, bề mặt glass có nền trắng đủ đặc. Ưu điểm: sang, thoáng, khác dashboard admin nhưng vẫn phù hợp dữ liệu khoa học và dễ chiếu. Nhược điểm: glow phải kiềm chế để không bị nhạt trên máy chiếu.
2. **Midnight neon.** Nền navy gần đen, đường dữ liệu và bản đồ neon. “Wow” mạnh trên màn hình tối nhưng rủi ro khó đọc và chói khi chiếu; lệch xa giao diện sáng đã chọn.
3. **Spotlight hybrid.** Khung sáng với sân khấu bản đồ/biểu đồ tối. Cân bằng sáng–tối nhưng tạo nhiều hệ màu cho Plotly và bố cục nặng hơn; không đồng nhất bằng Aurora.

Lý do chọn Aurora: người dùng đã chọn trực tiếp, và phương án này đạt cả “wow” lẫn yêu cầu mọi người nhìn đều đọc/hiểu được.

## 6. Ngôn ngữ thị giác

### Màu và ánh sáng

- Nền tổng thể gần trắng, hơi xanh; một khối sáng aurora lớn và mờ ở phía trên, gồm cyan, violet và lime với opacity thấp.
- Chữ chính navy rất đậm; chữ phụ slate đậm hơn bản hiện tại; không dùng xám nhạt cho thông tin bắt buộc.
- Accent chính cyan đậm đủ tương phản; violet là accent thứ hai; lime chỉ dùng cho highlight, không dùng cho chữ nhỏ.
- Màu dữ liệu và màu tăng/giảm vẫn phân biệt nhất quán với ý nghĩa hiện tại. Heatmap/PM2.5 giữ thang màu có ý nghĩa, chỉ chỉnh nền, đường và chữ xung quanh.
- Card: nền trắng khoảng 78–92% opacity, blur nhẹ, border trắng có alpha, shadow lan rộng nhưng rất nhạt. Vùng Plotly phải đủ đặc để đọc.
- Một grid/texture cực nhạt bằng CSS được phép, không dùng noise mạnh.

### Typography và icon

- Dùng system font hiện có để bảo đảm offline; tạo cảm giác cao cấp bằng cỡ chữ, độ đậm, tracking và khoảng trắng thay vì tải font mới.
- Brand dạng wordmark `D—TRACKER`, logo là quỹ đạo/điểm sáng tối giản bằng CSS/SVG.
- Hero 48–64px desktop, tiêu đề màn hình 28–36px, số chính 40–56px, tiêu đề card 18–22px, nội dung chính tối thiểu 15–16px.
- Chữ kỹ thuật không tăng mù ý: dùng nhãn ngắn và mở chi tiết khi cần.
- Icon dùng SVG inline đơn giản, không dùng emoji làm biểu tượng chức năng.

### Motion

- Khi tải: nền aurora xuất hiện trước, hero và stage fade/rise rất nhẹ trong khoảng 300–450ms.
- Aurora trôi cực chậm bằng CSS 18–24s; chỉ transform/opacity, không tạo animation loop bằng JS.
- Điểm địa điểm được chọn có halo pulse nhẹ; playback làm thanh tiến trình và điểm sáng hiện tại nổi bật, dữ liệu vẫn cập nhật theo nhịp hiện có.
- Chuyển tab có fade/rise ngắn; hover chỉ nâng tối đa 1–2px hoặc tăng border/glow nhẹ.
- `prefers-reduced-motion: reduce` tắt mọi chuyển động không cần thiết.

## 7. Bố cục và nội dung từng màn hình

### Khung dùng chung

1. **Topbar 64–72px, sticky:** wordmark, dataset switch, trạng thái live/replay, nút cập nhật/chạy lại. Tên dataset switch được rút gọn (“Theo giờ”, “Theo ngày”, “COVID”, “Mua sắm”); tên đầy đủ hiện ở tooltip/title và phần chọn dữ liệu.
2. **View tabs:** ba nhãn ngắn “Tổng quan”, “Bên trong mô hình”, “Lan truyền”; active state là pill/gạch sáng rõ, không chỉ đổi màu rất nhạt.
3. **Control dock:** chips đại lượng, địa điểm và horizon trong một thanh glass gọn. Desktop có thể sticky dưới topbar; mobile trở về flow thường để không chiếm màn hình.
4. **Playback dock:** play/pause, timeline, ngày hiện tại; được đưa gần stage chính thay vì trôi như một form control riêng.
5. **Footer/source:** một dòng gọn với nguồn và nút mở lưu ý dữ liệu. Nội dung trung thực chi tiết nằm trong `<details>`/popover có thể truy cập bằng bàn phím.

Các log cập nhật vẫn hiện khi job chạy, nhưng mặc định thu gọn thành trạng thái dễ hiểu; log kỹ thuật mở rộng được và lỗi không được ẩn.

### A. Tổng quan — sân khấu chính

Khung nhìn mục tiêu:

```text
D—TRACKER             THEO GIỜ  THEO NGÀY  COVID  MUA SẮM      ● LIVE

THẤY TRƯỚC NHỊP THAY ĐỔI.
PM2.5 · 63 tỉnh · dự báo 48 giờ

[Tổng quan] [Bên trong mô hình] [Lan truyền]
[PM2.5] [PM10] ...     [Hà Nội ▾]   [24 giờ ▾]

┌────────────────────────────────────────┬─────────────────────────┐
│ BẢN ĐỒ             Hiện tại|Dự báo|Nhóm │ HÀ NỘI                │
│                                        │ 42 µg/m³    ↗ 18%        │
│           BẢN ĐỒ LỚN / 63 ĐIỂM         │ Hiện tại    Sau 24 giờ  │
│           + halo ở điểm được chọn      │ ┌─────────────────────┐ │
│                                        │ │ MINI FORECAST       │ │
│                                        │ └─────────────────────┘ │
│                                        │ “Nồng độ tăng …”       │
├────────────────────────────────────────┴─────────────────────────┤
│ ▶  ━━━━━━━━━━━━━━━━━●━━━━━━━━━━━━       28/11 · 14:00          │
└──────────────────────────────────────────────────────────────────┘

TOÀN CẢNH & DỰ BÁO TRƯỢT                      [Thực tế] [Dự báo]
```

- Không có đoạn mô tả dài trên fold. Một headline chung, một dòng ngữ cảnh dataset, và một câu insight chính.
- Bản đồ chiếm khoảng 2/3 chiều rộng stage. Chế độ Hiện tại/Dự báo/Nhóm vùng vẫn đầy đủ; click chấm chọn tỉnh vẫn hoạt động.
- Cột phải chỉ có tên địa điểm, hiện tại, dự báo, thay đổi, mini forecast và insight quan trọng nhất. Các insight còn lại nằm trong “Xem thêm nhận định”.
- Card AQI/hạng mức PM2.5 vẫn hiện khi phù hợp; đơn vị và mốc thời gian phải luôn rõ.
- Biểu đồ toàn chuỗi nằm ngay dưới stage, dùng legend trực quan thay cho đoạn giải thích dài.

### B. Bên trong mô hình — giải thích bằng hình

- Headline ngắn: **“Từ dữ liệu đến dự báo.”**
- Dải năm bước chỉ còn: `Cửa sổ → Phân rã → Động lực → MDL → Dự báo`. Mỗi bước có một cụm 2–4 chữ hoặc giải thích mở rộng, không còn năm đoạn văn hiển thị cùng lúc.
- Giữ sáu nội dung/biểu đồ hiện tại: cửa sổ & dự báo, ba lớp phân rã, W_core, quyết định MDL, W_key và W_loc.
- Lưới desktop hai cột, card có thứ bậc; tiêu đề dùng ngôn ngữ ngắn: “Cửa sổ & dự báo”, “Ba lớp phân rã”, “Động lực ẩn”, “Giữ hay đổi?”, “Nhóm đại lượng”, “Nhóm vùng”.
- MDL làm rõ verdict bằng một chip lớn (“GIỮ REGIME” / “ĐỔI REGIME”), hai thanh chi phí và con số. Lịch sử rank dài được thu gọn sau control “Xem lịch sử”.
- Mọi câu giải thích kỹ thuật hiện tại được giữ trong phần “Giải thích” mở rộng của card tương ứng; không đưa thêm khẳng định mới về mô hình.

### C. Lan truyền — kể một câu chuyện dữ liệu

- Headline ngắn: **“Nhìn thấy dòng lan truyền.”**
- Stage đầu tiên tiếp tục là bản đồ lớn. Nhóm vùng, mũi tên và centroids được tăng độ nổi bật bằng halo/đường sáng nhẹ; không làm thay đổi hình học hay giá trị.
- Cột phải ưu tiên tối đa ba dòng lan truyền quan trọng và thay đổi lớn nhất. Bảng/đầy đủ danh sách mở rộng hoặc nằm dưới, tùy không gian; không cắt dữ liệu khỏi DOM/API.
- Hai card dưới giữ timeline regime và MAE. MAE có một con số tổng hợp lớn, baseline rõ ràng, biểu đồ chi tiết bên dưới; không tự suy ra “tốt hơn” nếu dữ liệu không ủng hộ.
- Tooltip vẫn chứa đầy đủ thời gian, rank, nhóm và giá trị.

## 8. Cách giảm chữ mà vẫn hiểu

- Mỗi card chỉ còn một heading và tối đa một subtitle ngắn; những mô tả nhiều câu chuyển vào `<details>` với summary rõ ràng.
- Legend và nhãn trực tiếp thay cho đoạn hướng dẫn dài.
- Insight ưu tiên câu đầu tiên/quan trọng nhất; giữ nguyên phát biểu do API sinh, không rewrite thành khẳng định nhân quả.
- Các con số lớn phải đi cùng nhãn ngắn, đơn vị và thời gian; không dùng số lớn vô nghĩa chỉ để trang trí.
- Các thông tin bắt buộc về nguồn, replay/live và giới hạn dữ liệu được rút gọn ở lớp hiển thị đầu nhưng có bản đầy đủ trong phần mở rộng.

## 9. Responsive, accessibility và hiệu năng

- **≥1280px:** stage hai cột, map khoảng 2/3; màn hình đầu tiên ưu tiên hero + stage + playback.
- **960–1279px:** giảm khoảng trắng và cỡ hero; stage vẫn hai cột nếu đủ rộng, control dock wrap có chủ đích.
- **<960px:** stage một cột, cột chỉ số đặt sau bản đồ hoặc thành hàng chỉ số trước mini forecast; Plotly resize đúng.
- **≤640px:** topbar/control dock không sticky; dataset/tabs scroll ngang có kiểm soát nhưng body không tràn ngang; số và heading nhỏ lại vừa đủ; target chạm khoảng 44px.
- Focus ring cyan/navy rõ, `aria-pressed`/tab state cập nhật đúng, details/popover dùng được bằng bàn phím.
- Không thêm request mạng hay thư viện; không tạo loop `requestAnimationFrame` cho nền. Dùng `Plotly.react` và nhịp playback như hiện tại.
- Thêm favicon local/data-URI để loại bỏ lỗi 404 hiện có.

## 10. Thực hiện và kiểm chứng

### File dự kiến

- Sửa chính: `web/static/index.html`, `web/static/style.css`, `web/static/app.js`.
- Có thể thêm asset SVG/favicon rất nhỏ trong `web/static/` nếu cần.
- Cập nhật `web/README.md` chỉ khi tên màn hình hoặc hành vi giao diện thay đổi cần tài liệu hóa.
- Thêm test mới nếu có thể kiểm tra hợp lý bằng hạ tầng hiện tại; không dựng test framework mới chỉ cho CSS.

### Quy trình bắt buộc theo yêu cầu người dùng

1. Agent chính triển khai code và chạy kiểm tra tĩnh/unit phù hợp.
2. Sau khi code xong, **mỗi đợt kiểm tra headless browser được giao cho một subagent mới**, không làm trong cùng phiên với agent vừa code.
3. Subagent kiểm tra 1440×900, 1280×800, 390×844; cả ba tab, đổi map mode, chọn địa điểm, đổi horizon/dataset, play/pause, console, network error và tràn ngang.
4. Nếu lỗi nằm trong phạm vi redesign và chẩn đoán rõ, subagent có thể sửa code rồi tự kiểm tra lại bằng browser trong phiên của subagent đó. Agent chính tiếp tục sau khi nhận báo cáo.
5. Mỗi prompt kiểm tra hoặc prompt tạo/chỉnh ảnh có **tối đa 4 ảnh tham chiếu**; ưu tiên tối đa 3 screenshot mỗi vòng để giữ dưới giới hạn.
6. Không bấm refresh/run stream trong kiểm tra mặc định để tránh thay đổi dữ liệu; kiểm tra nút bằng trạng thái/disabled/handler khi không thể mock an toàn.

### Tiêu chí nghiệm thu

- Không lỗi JavaScript, Plotly hay favicon; không request asset mới bị 404.
- Không tràn ngang ở ba viewport; nội dung và control chính không bị che.
- Toàn bộ chức năng cũ còn đúng, số liệu không đổi, API tests hiện có vẫn pass.
- Ảnh chụp Tổng quan 1440×900 cho thấy rõ Aurora, hero, map, chỉ số và playback; chữ chính đọc được, không còn các đoạn mô tả dài.
- `prefers-reduced-motion` tắt animation nền và chuyển cảnh không cần thiết.
- Một subagent browser cuối xác nhận kết quả sau mọi sửa đổi; agent chính không tuyên bố hoàn thành chỉ dựa trên code review.

## 11. Phần người triển khai tự quyết

- Giá trị màu hex, kích thước chính xác trong các khoảng trên, mức blur/shadow và easing.
- Chọn pseudo-element hay SVG inline cho aurora/logo, miễn không thêm dependency và vẫn responsive.
- Cách DOM hóa phần mở rộng (native `<details>` ưu tiên) và cách gom existing insights mà vẫn giữ nội dung.
- Chi tiết CSS Plotly/halo không làm thay đổi giá trị hoặc tương tác.
- Có giữ subtitle nào ở lớp ngoài hay chuyển toàn bộ vào details, dựa trên độ dài thực tế ở từng dataset.

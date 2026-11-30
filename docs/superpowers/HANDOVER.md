# Mục đích dự án — Demo D-Tracker (CS313)

## Mục đích

Tái cài đặt **D-Tracker** (KDD 2025 — *Modeling Interest Diffusion in Social Activity Tensor Data Streams*) và dựng thành **demo web chạy được**, không chỉ là notebook nghiên cứu.

## Demo cần trả lời gì

Dữ liệu Google Trends theo tuần, dạng tensor **(thời gian × từ khóa × địa điểm)**. Demo phải cho người xem thấy D-Tracker làm được ba điều mà bảng Excel không làm được:

1. **Tách xu hướng thật khỏi cú sốt ảo.** Một video lan truyền gây tăng 1–2 tuần rồi tắt — mô hình phải đưa nó vào lớp **outlier** (`X̂_o`), không lẫn vào **xu hướng** (`X̂_d`).
2. **Tự gom nhóm.** Nhờ phân rã Tucker, mô hình tự chỉ ra **từ khóa nào cùng một nhóm nhu cầu** và **địa phương nào có cơ cấu nhu cầu giống nhau** — không ai phải gán nhóm tay.
3. **Dự báo và cập nhật.** Dự báo các tuần tiếp theo, và khi quy luật thay đổi thì tự chuyển sang "regime" mới thay vì giả vờ dữ liệu cũ còn đúng.

## Ai dùng và để làm gì

Chủ shop và người làm kho vận nhìn thấy **nhu cầu đang dịch chuyển về đâu** để điều hàng trước; người xem hiểu rằng một cú tăng mạnh chưa chắc là xu hướng thật. Vì vậy văn bản trên giao diện chỉ được phát biểu **"mức quan tâm tăng/giảm ở đâu"**, không được suy diễn nguyên nhân.

## Ràng buộc phương pháp

- Chủ đề demo: **thương mại điện tử VN**, mức quan tâm theo tỉnh cho các ngành hàng. Có thêm một dataset phụ **Trường Giang** để so sánh.
- Dữ liệu chỉ là **tìm kiếm web** (loại trừ News), để lời giải thích trung tính về mặt nội dung.
- Với chủ đề nhạy cảm: chỉ từ khóa trung tính, chỉ nói "mức quan tâm", không bàn nguyên nhân.
- Demo là **phát lại dữ liệu lịch sử theo tuần**, có nhãn "mô phỏng" rõ ràng — Google Trends không có dữ liệu real-time, nên không được trình bày như thể là live.
- Đây là **bản tự cài đặt lại theo paper**, không copy code gốc của tác giả.

## Tiêu chí thành công

- Một lệnh **`docker compose up`** là mở trình duyệt thấy demo chạy, không cần đọc README, không cần cài gì ngoài Docker.
- Mỗi thay đổi được kiểm bằng **CI chạy thật** (test thư viện, test hợp đồng dữ liệu, build Docker, smoke test).
- Mọi con số trên demo có thể truy ngược về một dataset đã validate, có ghi nguồn và ngày tải.

# Thiết kế: làm rõ input window trong card Dự báo

Ngày: 2026-11-30. Trạng thái lưu trong repo: uncommitted theo lựa chọn hiện có của người dùng; không commit/push.

## Mục đích

Card **Dự báo** (trước đây “WALK-FORWARD REPLAY / Một bước dự báo”) cần cho thấy trực tiếp dữ liệu nào đã được dùng làm input tại bước đang xem, cùng một phần lịch sử ngay trước input window để người đọc định vị window trong quá khứ. Đồng thời bỏ các khối chữ mà người dùng đã chỉ định xoá.

## Phạm vi chấp nhận

1. **Xoá nội dung**
   - Xoá toàn bộ `<footer>` gồm dòng tái cài đặt D-Tracker/CS313, nguồn hiện tại và disclosure “Nguồn & lưu ý”. Đây chỉ là xoá chữ trên UI, không xoá dataset, metadata nguồn hay API.
   - Xoá riêng đoạn `<p>` “Đường xám là dữ liệu thật…” trong disclosure **Toàn cảnh toàn bộ dataset**. Giữ disclosure và `rollingPlot`.
   - Heading card chỉ còn **Dự báo**. Bỏ kicker “WALK-FORWARD REPLAY”, tiêu đề “Một bước dự báo” và dòng phase “1 · … / 3 · Đối chiếu thực tế” khỏi heading. Giữ controls, walk-forward, nút đối chiếu và MAE hiện có.

2. **Hiển thị input window và lịch sử bổ sung**
   - Vẽ vùng tô nhạt đúng từ `detail.window[0]` tới `detail.window[1]`; các vạch mốc phải tương ứng đúng hai đầu input window. Vùng forecast hiện có vẫn kết thúc đúng `detail.horizon_date` theo lựa chọn \(h\).
   - Lấy lịch sử trước window từ `S.series.dates/values` đã tải bằng API hiện có, đúng dataset/keyword/location/step hiện tại. Không refit, không tạo dữ liệu và không thêm API/backend field.
   - Số mốc đề xuất: `min(24, max(1, floor(lc × 10%)))`, nhưng không vượt lịch sử thật có sẵn. AQ hourly tối đa 24 giờ, Crypto 24 mốc = 2 giờ, dataset tuần khoảng 10 tuần. Nếu window bắt đầu ở đầu dataset, hiển thị 0 mốc bổ sung; không backfill giả.
   - Đường context có màu xám nhạt, được nối tới điểm thật đầu input window để tránh đứt nét. Input/forecast values hiện có giữ nguyên.
   - Một caption ngắn ghi khoảng input window và số mốc lịch sử bổ sung thực tế. Caption cập nhật lại khi đổi dataset/step/keyword/location/horizon và khi có async selection mới.

3. **Tương thích**
   - Không thay đổi API, model, forecast values, hành vi chọn \(h\), playback, geo/network journey, matrix follow/pin hoặc updater ngoài phần giữ scheduler-off trong acceptance có kiểm soát.
   - Bỏ các tham chiếu JavaScript tới footer sau khi xoá DOM; cập nhật static DOM tests tương ứng. Không dependency mới.
   - Desktop/mobile giữ layout nội bộ, không page overflow mới.

## Cách tiếp cận đã chọn

**Dùng raw series có sẵn ở frontend**: ít thay đổi, đúng raw values và không mở rộng model/API.

Đã loại phương án backend thêm `input_context`: kết quả nhìn giống nhau nhưng mở rộng response không cần thiết. Phương án chỉ tô window mà không lấy lịch sử trước đó không đáp ứng yêu cầu “mở rộng về quá khứ”.

## Kiểm chứng bắt buộc

- RED DOM cho các khối phải xoá/đổi tên và caption mới.
- RED behavior bằng dữ liệu độc lập/real browser: context là prefix thật ngay trước `window.start`, đúng số mốc/không âm/không giả tại đầu dataset; vùng input khớp hai đầu window; input/forecast values không đổi và forecast vẫn đúng \(h+1\) điểm.
- Kiểm đổi step/horizon/dataset, pending/phase behavior, mobile và không lỗi JS sau khi xoá footer.
- Full pytest suite và fresh browser acceptance; dữ liệu state trước/sau không đổi. Bật lại `CRYPTO_AUTO=1` sau acceptance nếu trước đó đã tạm dừng đúng điều kiện không writer.

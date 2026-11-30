# Dataset `vn_air` – chất lượng không khí theo tuần, 63 tỉnh/thành Việt Nam

- **Ngày tải:** 2026-11-29
- **Khoảng thời gian:** 2022-08-08 → 2026-11-16 (224 tuần, tuần bắt đầu thứ Hai)
- **Nguồn:** Copernicus Atmosphere Monitoring Service (CAMS global, ~40 km) qua Open-Meteo Air Quality API; điểm cháy: NASA FIRMS MODIS (file năm theo quốc gia).
- **`query` (đóng vai trò từ khóa):** PM2.5, PM10, NO2, CO, O3 (µg/m³ trong file `_raw`).
- **`geo`:** mã ISO 3166-2 của 63 tỉnh/thành (đơn vị trước sáp nhập 01/07/2025, giống Google Trends). Giá trị = nồng độ tại tỉnh lỵ. Cột `new_province` trong `demos/vn-air/provinces.csv` cho biết tỉnh mới (34).
- **Thang đo trong `vn_air.csv.gz`:** 0–100 theo từng chất (min-max riêng mỗi chất trên toàn bộ tỉnh × thời gian), để các chất có đơn vị khác nhau (CO lớn hơn PM2.5 hàng chục lần) không lấn át nhau, nhưng vẫn giữ chênh lệch mức giữa các tỉnh (điều kiện cần cho khuếch tán).
- **Từ khóa neo:** không cần (mọi chuỗi cùng đơn vị đo vật lý, không có chuẩn hóa theo truy vấn như Google Trends).

| Chất | min (µg/m³) | max (µg/m³) |
|---|---|---|
| CO | 98.34 | 1707.64 |
| NO2 | 0.18 | 59.54 |
| O3 | 20.52 | 181.59 |
| PM10 | 1.56 | 195.64 |
| PM2.5 | 1.53 | 134.35 |

| Mã | Tỉnh/thành | Thuộc tỉnh mới (2025) | Vùng | Điểm lấy mẫu |
|---|---|---|---|---|
| VN-01 | Lai Châu | Lai Châu | Bắc Bộ | Lai Châu |
| VN-02 | Lào Cai | Lào Cai | Bắc Bộ | Lào Cai |
| VN-03 | Hà Giang | Tuyên Quang | Bắc Bộ | Hà Giang |
| VN-04 | Cao Bằng | Cao Bằng | Bắc Bộ | Cao Bằng |
| VN-05 | Sơn La | Sơn La | Bắc Bộ | Sơn La |
| VN-06 | Yên Bái | Lào Cai | Bắc Bộ | Yên Bái |
| VN-07 | Tuyên Quang | Tuyên Quang | Bắc Bộ | Tuyên Quang |
| VN-09 | Lạng Sơn | Lạng Sơn | Bắc Bộ | Lạng Sơn |
| VN-13 | Quảng Ninh | Quảng Ninh | Bắc Bộ | Hạ Long |
| VN-14 | Hòa Bình | Phú Thọ | Bắc Bộ | Hòa Bình |
| VN-18 | Ninh Bình | Ninh Bình | Bắc Bộ | Ninh Bình |
| VN-20 | Thái Bình | Hưng Yên | Bắc Bộ | Thái Bình |
| VN-21 | Thanh Hóa | Thanh Hóa | Bắc Trung Bộ | Thanh Hóa |
| VN-22 | Nghệ An | Nghệ An | Bắc Trung Bộ | Vinh |
| VN-23 | Hà Tĩnh | Hà Tĩnh | Bắc Trung Bộ | Hà Tĩnh |
| VN-24 | Quảng Bình | Quảng Trị | Bắc Trung Bộ | Đồng Hới |
| VN-25 | Quảng Trị | Quảng Trị | Bắc Trung Bộ | Đông Hà |
| VN-26 | Thừa Thiên Huế | Huế | Bắc Trung Bộ | Huế |
| VN-27 | Quảng Nam | Đà Nẵng | Nam Trung Bộ | Tam Kỳ |
| VN-28 | Kon Tum | Quảng Ngãi | Nam Trung Bộ | Kon Tum |
| VN-29 | Quảng Ngãi | Quảng Ngãi | Nam Trung Bộ | Quảng Ngãi |
| VN-30 | Gia Lai | Gia Lai | Nam Trung Bộ | Pleiku |
| VN-31 | Bình Định | Gia Lai | Nam Trung Bộ | Quy Nhơn |
| VN-32 | Phú Yên | Đắk Lắk | Nam Trung Bộ | Tuy Hòa |
| VN-33 | Đắk Lắk | Đắk Lắk | Nam Trung Bộ | Buôn Ma Thuột |
| VN-34 | Khánh Hòa | Khánh Hòa | Nam Trung Bộ | Nha Trang |
| VN-35 | Lâm Đồng | Lâm Đồng | Nam Trung Bộ | Đà Lạt |
| VN-36 | Ninh Thuận | Khánh Hòa | Nam Trung Bộ | Phan Rang |
| VN-37 | Tây Ninh | Tây Ninh | Nam Bộ | Tây Ninh |
| VN-39 | Đồng Nai | Đồng Nai | Nam Bộ | Biên Hòa |
| VN-40 | Bình Thuận | Lâm Đồng | Nam Trung Bộ | Phan Thiết |
| VN-41 | Long An | Tây Ninh | Nam Bộ | Tân An |
| VN-43 | Bà Rịa – Vũng Tàu | TP. Hồ Chí Minh | Nam Bộ | Bà Rịa |
| VN-44 | An Giang | An Giang | Nam Bộ | Long Xuyên |
| VN-45 | Đồng Tháp | Đồng Tháp | Nam Bộ | Cao Lãnh |
| VN-46 | Tiền Giang | Đồng Tháp | Nam Bộ | Mỹ Tho |
| VN-47 | Kiên Giang | An Giang | Nam Bộ | Rạch Giá |
| VN-49 | Vĩnh Long | Vĩnh Long | Nam Bộ | Vĩnh Long |
| VN-50 | Bến Tre | Vĩnh Long | Nam Bộ | Bến Tre |
| VN-51 | Trà Vinh | Vĩnh Long | Nam Bộ | Trà Vinh |
| VN-52 | Sóc Trăng | Cần Thơ | Nam Bộ | Sóc Trăng |
| VN-53 | Bắc Kạn | Thái Nguyên | Bắc Bộ | Bắc Kạn |
| VN-54 | Bắc Giang | Bắc Ninh | Bắc Bộ | Bắc Giang |
| VN-55 | Bạc Liêu | Cà Mau | Nam Bộ | Bạc Liêu |
| VN-56 | Bắc Ninh | Bắc Ninh | Bắc Bộ | Bắc Ninh |
| VN-57 | Bình Dương | TP. Hồ Chí Minh | Nam Bộ | Thủ Dầu Một |
| VN-58 | Bình Phước | Đồng Nai | Nam Bộ | Đồng Xoài |
| VN-59 | Cà Mau | Cà Mau | Nam Bộ | Cà Mau |
| VN-61 | Hải Dương | Hải Phòng | Bắc Bộ | Hải Dương |
| VN-63 | Hà Nam | Ninh Bình | Bắc Bộ | Phủ Lý |
| VN-66 | Hưng Yên | Hưng Yên | Bắc Bộ | Hưng Yên |
| VN-67 | Nam Định | Ninh Bình | Bắc Bộ | Nam Định |
| VN-68 | Phú Thọ | Phú Thọ | Bắc Bộ | Việt Trì |
| VN-69 | Thái Nguyên | Thái Nguyên | Bắc Bộ | Thái Nguyên |
| VN-70 | Vĩnh Phúc | Phú Thọ | Bắc Bộ | Vĩnh Yên |
| VN-71 | Điện Biên | Điện Biên | Bắc Bộ | Điện Biên Phủ |
| VN-72 | Đắk Nông | Lâm Đồng | Nam Trung Bộ | Gia Nghĩa |
| VN-73 | Hậu Giang | Cần Thơ | Nam Bộ | Vị Thanh |
| VN-CT | Cần Thơ | Cần Thơ | Nam Bộ | Cần Thơ |
| VN-DN | Đà Nẵng | Đà Nẵng | Nam Trung Bộ | Đà Nẵng |
| VN-HN | Hà Nội | Hà Nội | Bắc Bộ | Hà Nội |
| VN-HP | Hải Phòng | Hải Phòng | Bắc Bộ | Hải Phòng |
| VN-SG | TP. Hồ Chí Minh | TP. Hồ Chí Minh | Nam Bộ | TP. Hồ Chí Minh |

**Lưu ý:** CAMS là dữ liệu *mô hình hóa + đồng hóa vệ tinh*, không phải số đo trạm quan trắc mặt đất.

"""34 provincial-level units of Vietnam after the 1 July 2025 merger.

Coordinates are the administrative centre of each unit (approximate, WGS84).
``region`` is only used to colour/label the UI.
"""

PROVINCES = [
    # id, name, lat, lon, region
    ("HNI", "Hà Nội", 21.028, 105.854, "Đồng bằng sông Hồng"),
    ("HPG", "Hải Phòng", 20.845, 106.688, "Đồng bằng sông Hồng"),
    ("HYN", "Hưng Yên", 20.646, 106.051, "Đồng bằng sông Hồng"),
    ("NBH", "Ninh Bình", 20.251, 105.975, "Đồng bằng sông Hồng"),
    ("BNH", "Bắc Ninh", 21.273, 106.195, "Đồng bằng sông Hồng"),
    ("QNH", "Quảng Ninh", 20.951, 107.080, "Đông Bắc"),
    ("TQG", "Tuyên Quang", 21.823, 105.214, "Đông Bắc"),
    ("CBG", "Cao Bằng", 22.666, 106.258, "Đông Bắc"),
    ("LSN", "Lạng Sơn", 21.853, 106.761, "Đông Bắc"),
    ("TNN", "Thái Nguyên", 21.594, 105.848, "Đông Bắc"),
    ("PTO", "Phú Thọ", 21.322, 105.402, "Đông Bắc"),
    ("LCI", "Lào Cai", 21.722, 104.911, "Tây Bắc"),
    ("LCU", "Lai Châu", 22.396, 103.458, "Tây Bắc"),
    ("DBN", "Điện Biên", 21.386, 103.023, "Tây Bắc"),
    ("SLA", "Sơn La", 21.327, 103.914, "Tây Bắc"),
    ("THA", "Thanh Hóa", 19.807, 105.776, "Bắc Trung Bộ"),
    ("NAN", "Nghệ An", 18.679, 105.681, "Bắc Trung Bộ"),
    ("HTH", "Hà Tĩnh", 18.343, 105.906, "Bắc Trung Bộ"),
    ("QTI", "Quảng Trị", 17.468, 106.622, "Bắc Trung Bộ"),
    ("HUE", "Huế", 16.464, 107.586, "Bắc Trung Bộ"),
    ("DNG", "Đà Nẵng", 16.054, 108.202, "Nam Trung Bộ"),
    ("QNI", "Quảng Ngãi", 15.120, 108.792, "Nam Trung Bộ"),
    ("KHA", "Khánh Hòa", 12.239, 109.197, "Nam Trung Bộ"),
    ("GLA", "Gia Lai", 13.776, 109.224, "Tây Nguyên"),
    ("DLK", "Đắk Lắk", 12.667, 108.038, "Tây Nguyên"),
    ("LDG", "Lâm Đồng", 11.940, 108.458, "Tây Nguyên"),
    ("HCM", "TP. Hồ Chí Minh", 10.776, 106.700, "Đông Nam Bộ"),
    ("DNI", "Đồng Nai", 10.957, 106.843, "Đông Nam Bộ"),
    ("TNH", "Tây Ninh", 10.535, 106.413, "Đông Nam Bộ"),
    ("CTO", "Cần Thơ", 10.045, 105.746, "Đồng bằng sông Cửu Long"),
    ("VLG", "Vĩnh Long", 10.254, 105.972, "Đồng bằng sông Cửu Long"),
    ("DTP", "Đồng Tháp", 10.360, 106.360, "Đồng bằng sông Cửu Long"),
    ("AGG", "An Giang", 10.012, 105.081, "Đồng bằng sông Cửu Long"),
    ("CMU", "Cà Mau", 9.177, 105.150, "Đồng bằng sông Cửu Long"),
]
assert len(PROVINCES) == 34

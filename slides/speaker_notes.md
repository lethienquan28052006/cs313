# Speaker notes — D-Tracker (CS313, Nhóm 3)

Ghi chú lời nói cho từng trang của `dtracker_talk.pdf` (58 trang). Số trang là số trang PDF, khớp với số ở góc dưới slide.
Mỗi trang gồm: **ý chính** (câu phải nói được) và **lời dẫn** (gợi ý cách nói, không cần đọc nguyên văn).
Khi sửa slide trên Overleaf, nhớ sửa luôn ghi chú tương ứng ở đây.

---

## Mở đầu

### Trang 1 — Cover
- **Ý chính:** Giới thiệu nhóm và paper.
- **Lời dẫn:** "Chào thầy và các bạn, nhóm 3 xin trình bày paper D-Tracker, đăng ở KDD 2025. Paper giải bài toán: dự báo mức độ quan tâm của người dùng tới một từ khóa, ở từng quốc gia, theo thời gian, và giải thích được vì sao nó thay đổi."

### Trang 2 — Nội dung
- **Lời dẫn:** "Bài gồm 5 phần: vấn đề, mô hình D-Tracker, cách tìm tham số, thực nghiệm của paper và của nhóm, cuối cùng là demo."

---

## Chương 1 — Vấn đề

### Trang 3 — Chương 01
- **Lời dẫn:** "Đầu tiên, bài toán là gì và vì sao nó khó."

### Trang 4 — Dữ liệu hoạt động xã hội
- **Ý chính:** Lượt tìm kiếm, lượt xem, bài đăng phản ánh con người đang quan tâm gì, ở đâu, khi nào.
- **Lời dẫn:** "Hãy đặt mình vào vai một nhà tiếp thị. Họ muốn biết ba điều: khu vực nào đang quan tâm sản phẩm, sự quan tâm đó lan giữa những khu vực nào, và sắp tới nó sẽ tăng hay giảm. Hình bên phải là Google Trends: từ khóa iPhone cứ mỗi mùa thu lại có một đỉnh, đúng lúc Apple ra máy mới. Câu hỏi của paper là: làm sao vừa dự báo, vừa giải thích được loại dữ liệu này, khi dữ liệu mới cứ liên tục đổ về."

### Trang 5 — Dữ liệu là một tensor 3 chiều
- **Ý chính:** Dữ liệu có 3 chiều: từ khóa × địa điểm × thời gian. Mỗi lần chỉ xét cửa sổ 𝒳_c gồm L_c bước gần nhất.
- **Lời dẫn:** "Mỗi tuần ta có một bảng: hàng là từ khóa, cột là quốc gia. Xếp các tuần lại thành một khối ba chiều. Một 'sợi' trong khối, ví dụ iPhone ở Việt Nam, là một chuỗi thời gian. Dữ liệu chảy vào liên tục, nên mỗi lần dự báo ta chỉ nhìn L_c bước gần nhất, gọi là cửa sổ 𝒳_c. Với bộ Device, L_c là 104 tuần, tức 2 năm."

### Trang 6 — Thách thức của bài toán
- **Ý chính:** 3 thách thức: mẫu hình phức tạp, biến đổi theo thời gian, luồng tensor lớn. Các cách làm cũ đều thiếu một mảnh.
- **Lời dẫn:** "Thứ nhất, xu hướng, mùa vụ, lan truyền và các cú sốc chồng lên nhau. Thứ hai, các mẫu đó thay đổi theo thời gian. Thứ ba, dữ liệu nhiều chiều và không có điểm dừng. Deep learning như PatchTST, Autoformer dự báo được nhưng khó giải thích và huấn luyện lại rất tốn. DISMO chạy được theo luồng nhưng không mô hình được lan truyền giữa các vùng. FluxCube bắt được lan truyền nhưng quá chậm cho streaming."

### Trang 7 — Mục tiêu của D-Tracker
- **Ý chính:** Interpretable, Automatic, Scalable.
- **Lời dẫn:** "D-Tracker nhắm ba mục tiêu. Interpretable: tách được xu hướng, mùa vụ, lan truyền và đọc được ai lan sang ai. Automatic: tự phát hiện lúc mẫu hình đổi, không có hyperparameter phải chỉnh. Scalable: chỉ giữ cửa sổ gần nhất, nên thời gian mỗi bước không tăng theo độ dài luồng."
- **Nếu bị hỏi về 'chạy thuần CPU':** paper không khẳng định điều đó; paper chỉ đo thời gian chạy (xem trang 42).

### Trang 8 — Bài toán: stream forecasting
- **Ý chính:** Input là cửa sổ 𝒳_c; output là (1) các mẫu hình theo thời gian và (2) dự báo L_f bước tới. Lặp lại mỗi khi có dữ liệu mới.
- **Lời dẫn:** "Phát biểu gọn lại: mỗi khi có tuần mới, D-Tracker nhận cửa sổ gần nhất, trả ra hai thứ: các mẫu hình (xu hướng, mùa vụ, lan truyền) và dự báo L_f bước tới. Khác forecasting thông thường ở chỗ: phải giải thích được, và phải chạy theo luồng."

---

## Chương 2 — Mô hình D-Tracker

### Trang 9 — Chương 02
- **Lời dẫn:** "Bây giờ đến mô hình. Ý tưởng gói trong ba chữ: trend, seasonal, outlier."

### Trang 10 — Ý tưởng tổng quan (công thức 1)
- **Ý chính:** 𝒳_c ≈ X̂_d + X̂_s + X̂_o.
- **Lời dẫn:** "Cái khó là xu hướng và lan truyền bị che bởi mùa vụ và các đỉnh bất thường. Nên D-Tracker tách cửa sổ thành ba khối cùng kích thước: trend chứa xu hướng và lan truyền, seasonal chứa các mẫu lặp lại, outlier chứa các điểm bất thường, rất thưa. Ba khối cộng lại xấp xỉ dữ liệu gốc. Các slide sau lần lượt mổ xẻ từng khối, bắt đầu từ trend."

### Trang 11 — Gom nhóm từ khóa và địa điểm
- **Ý chính:** 400 chuỗi thì quá nhiều; gom thành d_k nhóm từ khóa × d_l nhóm vùng = vài chuỗi ẩn.
- **Lời dẫn:** "Với Device, trend có 8 × 50 = 400 chuỗi, mỗi chuỗi một xu hướng riêng, nhìn vào không đọc ra được gì. Ý tưởng: gom từ khóa thành vài nhóm, gom quốc gia thành vài vùng. Với d_k = 3, d_l = 2 thì chỉ còn 6 chuỗi ẩn để đọc. Lưu ý đây là 'nhóm mềm': mỗi từ khóa thuộc mỗi nhóm với một mức độ, không phải 0 hoặc 1."

### Trang 12 — Phân rã Tucker (công thức 2)
- **Ý chính:** X̂_d = W(core) ×key W(key) ×loc W(loc). Ba khối và kích thước của chúng.
- **Lời dẫn:** "Công cụ để gom là phân rã Tucker. Khối trend lớn được viết thành một khối nhỏ W(core) chứa các chuỗi ẩn, nhân với hai ma trận: W(key) cho biết từ khóa nào thuộc nhóm nào, W(loc) cho biết nước nào thuộc vùng nào. Cả hai ma trận đều không âm. Phép nhân cụ thể nghĩa là gì, ta sẽ quay lại sau; bây giờ tập trung vào khối W(core)."

### Trang 13 — Cập nhật W(core) từ t sang t+1
- **Ý chính:** Mỗi lát cắt của W(core) là ma trận nhóm từ khóa × nhóm vùng. w_21(t+1) phụ thuộc vào chính nó (phản ứng) và các ô cùng hàng ở vùng khác (khuếch tán).
- **Lời dẫn:** "Cắt W(core) tại một thời điểm, ta được một bảng nhỏ: hàng là nhóm từ khóa, cột là nhóm vùng. Câu hỏi: ô w_21 ở tuần sau phụ thuộc vào gì? Một là chính nó ở tuần này: tự tăng hay tự giảm, gọi là phản ứng. Hai là các ô cùng hàng, tức cùng nhóm từ khóa nhưng ở vùng khác: chúng kéo w_21 lên hoặc xuống, gọi là khuếch tán."

### Trang 14 — Phản ứng và khuếch tán ngoài đời
- **Ý chính:** Hai ví dụ: COVID-19 và iPhone mới. Kết quả thật: iPhone lan từ Mỹ, châu Âu, Trung Quốc sang phần còn lại.
- **Lời dẫn:** "Với COVID: phản ứng là dịch lây trong một thành phố, nhanh hay chậm tùy giãn cách; khuếch tán là người đi lại giữa các thành phố, dịch lan từ vùng nặng sang vùng nhẹ. Với iPhone: phản ứng là sức hút tại chỗ nhờ quảng cáo; khuếch tán là sự quan tâm lan qua biên giới. Bản đồ bên phải là kết quả thật của paper trên bộ Device."
- **Lưu ý:** ví dụ COVID là minh họa của nhóm; bản đồ là kết quả của paper.

### Trang 15 — Phương trình phản ứng–khuếch tán (công thức 3)
- **Ý chính:** dw_ij/dt = a_ij·w_ij + Σ d_ijj′(w_ij′ − w_ij).
- **Lời dẫn:** "Viết ý đó thành phương trình, mượn từ hóa học: chất đi từ nơi nồng độ cao sang nơi nồng độ thấp. Số hạng đầu a_ij·w_ij là phản ứng: a dương thì tăng, a âm thì giảm. Số hạng sau là khuếch tán: d_ijj′ là độ mạnh lan từ vùng j′ sang vùng j. Nếu vùng j′ đang quan tâm nhiều hơn vùng j, thì w_ij bị kéo lên, giống hai bình nước nối nhau trên hình."

### Trang 16 — Definition 1
- **Ý chính:** θ = {A, 𝒟}; f_θ(θ, w₀, L) sinh W(core) dài L từ trạng thái đầu w₀.
- **Lời dẫn:** "Đây là định nghĩa của paper. Bộ tham số của hệ là θ gồm A (các tốc độ tăng a_ij) và 𝒟 (các độ mạnh lan d_ijj′). Hàm f_θ nhận θ và trạng thái ban đầu w₀, rồi sinh ra chuỗi W(core) dài L bước. Với Device chỉ có vài chục con số."

### Trang 17 — Sinh W(core) từ w₀
- **Ý chính:** w₀ → w(1) → … → w(L_c), mỗi mũi tên là một bước áp dụng phương trình (3); xếp lại thành khối W(core).
- **Lời dẫn:** "f_θ dùng để làm gì? Giống một mô phỏng: biết luật θ và điểm xuất phát w₀ là tính được trạng thái ở mọi thời điểm sau. Chạy L_c bước, xếp các lát cắt lại, ta có toàn bộ W(core) của cửa sổ. θ và w₀ được chọn sao cho kết quả khớp với dữ liệu; cách chọn nằm ở chương 3."

### Trang 18 — Chạy tiếp f_θ: W(core) của tương lai
- **Ý chính:** W(core) tương lai = f_θ(θ, w(t_c), L_f).
- **Lời dẫn:** "Muốn dự báo thì cứ chạy tiếp mô phỏng: cùng bộ θ, nhưng xuất phát từ trạng thái cuối cửa sổ w(t_c), chạy thêm L_f bước. Phần liền nét là khớp dữ liệu đã có, phần nét đứt là dự báo."

### Trang 19 — Vì sao cần ×key W(key), ×loc W(loc)
- **Ý chính:** Tại mỗi t, X̂_d(t) = W(key)ᵀ · W(core)(t) · W(loc): nhân ma trận hai phía. Pipeline dự báo.
- **Lời dẫn:** "W(core) chỉ có vài chuỗi theo nhóm. Để ra được iPhone ở từng nước, ta nhân hai phía: W(key) phân phối nhóm ra từng từ khóa, W(loc) phân phối vùng ra từng nước. Với Device, 6 số ẩn thành 400 số thật. Ghép lại thành pipeline dự báo: chạy tiếp f_θ để có W(core) tương lai, nhân qua hai ma trận, cộng phần mùa vụ là ra dự báo. W(key) và W(loc) giữ nguyên trong cùng một giai đoạn."

### Trang 20 — Definition 2
- **Ý chính:** θ_d = {W(key), W(loc), θ} đủ để dựng lại và dự báo toàn bộ trend.
- **Lời dẫn:** "Gom lại, bộ tham số của trend là θ_d gồm hai ma trận chiếu và θ. Chỉ với bộ này, ta dựng lại được toàn bộ khối trend, và dự báo được trend tương lai."

### Trang 21 — Seasonal tensor (công thức 4)
- **Ý chính:** X̂_s là tổng của d_s mẫu mùa vụ chung; mỗi mẫu gồm một dòng của S(time), S(key), S(loc).
- **Lời dẫn:** "Sang mùa vụ. Thay vì lưu cả khối, paper nén vào ba ma trận. Mỗi mẫu mùa vụ r được mô tả bởi ba thứ: khi nào lên đỉnh (S(time)), mạnh ở từ khóa nào (S(key)), mạnh ở nước nào (S(loc)). Mỗi chuỗi thật nhận một tỉ lệ khác nhau của từng mẫu, rồi cộng chồng lên nhau."

### Trang 22 — Ví dụ seasonal
- **Ý chính:** "iPhone ở Mỹ" = mẫu 1 × (0.8·0.7) + mẫu 2 × (0.3·0.8).
- **Lời dẫn:** "Ví dụ: có hai mẫu, mẫu 1 đỉnh mùa thu, mẫu 2 đỉnh cuối năm. Nhìn hai bảng, iPhone theo mẫu 1 với mức 0.8, Mỹ theo mẫu 1 với mức 0.7. Nên mùa vụ của iPhone ở Mỹ là mẫu 1 nhân 0.56 cộng mẫu 2 nhân 0.24. Các con số này là minh họa."

### Trang 23 — Definition 3
- **Ý chính:** θ_s = {S(time), S(key), S(loc)}; chỉ cần d_s(L_c + k + l) số thay vì k·l·L_c.
- **Lời dẫn:** "Bộ tham số mùa vụ là θ_s. Lợi ích là nén rất mạnh: với Device và d_s = 2 chỉ cần 324 số thay vì 41 600."

### Trang 24 — Outlier tensor
- **Ý chính:** X̂_o chỉ chứa điểm bất thường, rất thưa. Tách riêng để không kéo lệch trend và seasonal.
- **Lời dẫn:** "Thành phần cuối là outlier: hầu hết bằng 0, chỉ vài ô khác 0, ví dụ một tuần có tin nóng làm lượt tìm tăng vọt. Nếu để cú sốc đó lại, nó sẽ kéo lệch cả trend lẫn mùa vụ."

### Trang 25 — Tổng hợp tham số
- **Ý chính:** Θ = {θ_d, θ_s, X̂_o} cho một giai đoạn (Def. 4); 𝓕 = {Θ₁, …, Θ_N} cho toàn bộ (Def. 5).
- **Lời dẫn:** "Tổng hợp: một mô hình Θ gồm tham số trend, tham số mùa vụ và outlier, mô tả một giai đoạn. Khi hành vi thay đổi, D-Tracker chuyển sang giai đoạn mới với Θ mới. Toàn bộ D-Tracker là tập 𝓕 các Θ đó. Câu hỏi tiếp theo: làm sao tìm ra tất cả các tham số này?"

---

## Chương 3 — Tìm tham số

### Trang 26 — Chương 03
- **Lời dẫn:** "Chương này đi theo nguyên tắc: ý tưởng trước, công thức sau."

### Trang 27 — Cần ước lượng những gì?
- **Ý chính:** Hai loại ẩn số: giá trị tham số (khi cấu trúc đã biết) và cấu trúc mô hình.
- **Lời dẫn:** "Có hai loại thứ chưa biết. Một là giá trị của các tham số trong Θ, khi đã biết có bao nhiêu nhóm: cái này do ModelEstimation, tức thuật toán ALS, lo. Hai là cấu trúc: bao nhiêu nhóm từ khóa, nhóm vùng, mẫu mùa vụ, và lúc nào thêm Θ mới: cái này do MDL lo."

### Trang 28 — Vòng lặp streaming
- **Ý chính:** Cắt cửa sổ → ModelEstimation → ModelUpdate → Forecast → lặp lại.
- **Lời dẫn:** "Mỗi khi có dữ liệu mới: cắt cửa sổ, ước lượng một mô hình ứng viên Θ′, quyết định có giữ Θ′ không, rồi dự báo. Mô hình chỉ khởi tạo một lần ở đầu, sau đó cập nhật dần theo dữ liệu mới."

### Trang 29 — ModelEstimation (ALS)
- **Ý chính:** 4 bước xoay vòng, mỗi bước chỉ sửa một nhóm tham số và khớp với phần dư mà các nhóm khác chưa giải thích.
- **Lời dẫn:** "Sửa tất cả cùng lúc thì khó, nên ta sửa từng nhóm, giữ cố định phần còn lại. Bước 1 chỉnh θ và w₀; bước 2 chỉnh W(key), W(loc); hai bước này khớp với dữ liệu trừ mùa vụ và outlier. Bước 3 chỉnh mùa vụ, khớp với dữ liệu trừ trend và outlier. Bước 4 chọn outlier. Lặp đến khi hội tụ."

### Trang 30 — Cập nhật θ và w₀ (công thức 5)
- **Ý chính:** Chọn θ, w₀ để trend do mô hình sinh ra khớp nhất với trend còn lại của dữ liệu. Giải bằng Levenberg–Marquardt.
- **Lời dẫn:** "Vòng lặp rất tự nhiên: đoán θ và w₀, chạy mô phỏng ra trend, so với trend còn lại của dữ liệu, chỉnh để sai số giảm. Hình bên phải là đường mô phỏng tiến dần tới dữ liệu qua từng vòng. Vì kết quả mô phỏng phụ thuộc phi tuyến vào θ, paper dùng Levenberg–Marquardt: gần nghiệm thì đi nhanh như Gauss–Newton, xa nghiệm thì đi an toàn như gradient descent."

### Trang 31 — Cập nhật W(key), W(loc) (công thức 6, 7)
- **Ý chính:** Nhân mỗi phần tử với tỉ số P/Q; luôn không âm. Dựa trên Nonnegative Tucker Decomposition [24].
- **Lời dẫn:** "Ý tưởng: mỗi phần tử của W được nhân với tỉ số P chia Q. P là mức dữ liệu đòi hỏi, Q là mức mô hình đang cho. Thiếu thì tỉ số lớn hơn 1, phần tử tăng; thừa thì giảm; vừa thì đứng yên. Ví dụ 0.40 nhân 1.5 thành 0.60. Vì chỉ nhân với số dương nên W luôn không âm, đúng yêu cầu của mô hình. Công thức này paper lấy từ công trình Nonnegative Tucker Decomposition của Kim và Choi."

### Trang 32 — Cập nhật θ_s (công thức 8, 9)
- **Ý chính:** Khóa hai ma trận, giải ma trận còn lại bằng nghiệm đóng; xoay vòng. CP-ALS theo Kolda & Bader [25].
- **Lời dẫn:** "Giải cả ba ma trận mùa vụ cùng lúc thì khó. Nhưng nếu khóa hai cái, cái thứ ba chỉ còn là bình phương tối thiểu tuyến tính, có nghiệm đóng. Cứ xoay vòng: lượt 1 giải S(time), lượt 2 giải S(key), lượt 3 giải S(loc), lặp lại. Đây là thuật toán CP-ALS chuẩn."

### Trang 33 — Vấn đề: còn 3 câu hỏi ALS chưa trả lời
- **Ý chính:** Outlier là điểm nào? d_k, d_l, d_s bằng mấy? Lúc nào đổi mô hình? Đặt tay thì lỗi thời; chỉ nhìn sai số thì học vẹt.
- **Lời dẫn:** "ALS khớp được giá trị khi cấu trúc đã cho trước. Nhưng còn ba câu hỏi nó không tự trả lời được. Đặt tay thì không ổn: dữ liệu đổi là lỗi thời. Còn nếu chỉ nhìn sai số thì bị lừa: mô hình càng to sai số càng nhỏ, máy sẽ luôn chọn mô hình to nhất, tức là học vẹt. Ta cần một thước đo duy nhất, vừa thưởng việc đoán trúng, vừa phạt việc làm mô hình phình to."

### Trang 34 — MDL: gửi dữ liệu sao cho tốn ít bit nhất (công thức 10)
- **Ý chính:** ⟨𝒳;𝓕⟩ = ⟨𝓕⟩ + ⟨𝒳|𝓕⟩: tổng dung lượng = lưu quy luật + lưu sai số. Quy luật tốt nhất là quy luật tốn ít tổng dung lượng nhất.
- **Lời dẫn:** "Thước đo đó là MDL. Hãy tưởng tượng bạn muốn gửi bảng dữ liệu khổng lồ này cho một người bạn qua tin nhắn. Cách 1: gửi thẳng bảng số thô, rất tốn dung lượng. Cách 2: gửi quy luật, ví dụ 'tháng 9 iPhone tăng vọt ở Mỹ, vài tuần sau lan sang Việt Nam', cộng vài sai lệch nhỏ mà quy luật chưa giải thích. Công thức 10 chỉ là phép cộng hai phần dung lượng đó. Quy luật nào làm tổng nhỏ nhất thì là quy luật 'xịn' nhất."

### Trang 35 — Hóa đơn phần 1: tiền lưu quy luật ⟨𝓕⟩
- **Ý chính:** ⟨𝓕⟩ = Σ⟨Θ⟩; mỗi con số trong mô hình phải trả tiền cho vị trí và giá trị. Mô hình càng nhiều số càng đắt.
- **Lời dẫn:** "Coi tổng dung lượng như một hóa đơn. Phần 1 là tiền lưu quy luật. Mỗi con số trong mô hình là một món hàng: phải ghi nó nằm ở đâu và giá trị bao nhiêu. Mô hình gọn 6 số thì rẻ, mô hình phình to 32 số thì đắt. Nhiều nhóm ẩn, nhiều outlier, nhiều giai đoạn đều làm phần này đắt lên."
- **Nếu bị hỏi chi tiết:** mỗi số khác 0 tốn khoảng (log của số hàng + log của số cột) bit cho vị trí và 32 bit cho giá trị; công thức đầy đủ ở §4.2 của paper.

### Trang 36 — Hóa đơn phần 2: tiền lưu sai số ⟨𝒳|𝓕⟩
- **Ý chính:** ⟨𝒳|𝓕⟩ = Σ −log₂ p(sai số). Sai số nhỏ, hay gặp thì mã ngắn; sai số lớn, hiếm thì mã dài.
- **Lời dẫn:** "Phần 2 là tiền lưu sai số. Giống nhắn tin: chữ hay dùng thì viết tắt, chữ hiếm mới gõ đầy đủ. Sai số nhỏ thì hay gặp nên mã ngắn, sai số lớn thì hiếm nên mã dài. Mô hình đoán trúng thì đa số sai số nhỏ, hóa đơn rẻ; đoán tệ thì hóa đơn đắt."
- **Nếu bị hỏi về phân phối chuẩn / CLT:** paper giả định sai số theo Gaussian để tính số bit, không dùng CLT. CLT chỉ là lý do trực giác: sai số là tổng của nhiều nhiễu nhỏ nên thường có dạng chuông. Các cú sốc lớn vi phạm giả định này thì được tách sang outlier.

### Trang 37 — Dùng hóa đơn bit để chọn mô hình
- **Ý chính:** Hai phần hóa đơn là thước đo để chấm điểm. Sinh ứng viên → khớp bằng ALS → tính hóa đơn → chọn rẻ nhất.
- **Lời dẫn:** "Hai phần hóa đơn không tự tìm ra tham số; chúng dùng để chấm điểm. Mỗi khi có dữ liệu mới: sinh vài ứng viên, giữ nguyên số nhóm hoặc đổi một giá trị lên xuống 1; khớp từng ứng viên bằng ALS; tính hóa đơn; chọn cái rẻ nhất. Cùng phép so đó quyết định có thêm mô hình mới Θ′ hay không. Outlier cũng vậy: chỉ giữ một điểm nếu nó làm tổng bit giảm, nên đỉnh lớn được giữ, nhiễu nhỏ về 0. Lần đầu tiên thì thử hết các tổ hợp nhỏ. Tóm lại: ALS tìm giá trị, hóa đơn bit chấm điểm, chọn rẻ nhất, nên không cần hyperparameter."
- **Nếu bị hỏi "tổng bit lớn hay nhỏ thì là tốt":** con số tuyệt đối không có ý nghĩa; chỉ dùng để so các phương án trên cùng một dữ liệu.

### Trang 38 — Pipeline tổng của D-Tracker
- **Ý chính:** Toàn bộ vòng lặp: dữ liệu mới → ALS → ứng viên Θ′ → MDL (ModelUpdate, RankUpdate) → Forecast → tuần sau lặp lại.
- **Lời dẫn:** "Đây là bức tranh toàn cảnh. Ước lượng Θ bằng ALS, mỗi nhóm khớp phần dư của nhóm khác. Cấu trúc do MDL chọn. Dự báo bằng cách chạy tiếp hệ phản ứng–khuếch tán rồi chiếu về dữ liệu thật. Mỗi tuần lặp lại một lần."

---

## Chương 4 — Thực nghiệm

### Trang 39 — Chương 04
- **Lời dẫn:** "Phần này gồm kết quả của paper và kết quả nhóm chạy lại."

### Trang 40 — Thiết lập thực nghiệm
- **Ý chính:** 6 dataset (5 Google Trends theo tuần, Covid-19 theo ngày), L_c = 104 tuần, L_f = 13/26/39 tuần, MAE và RMSE, 7 baseline.
- **Lời dẫn:** "Paper dùng 5 bộ Google Trends theo tuần từ 2010 đến 2022 và 1 bộ Covid-19 theo ngày, đều chuẩn hóa về khoảng 0 đến 1. So với 7 baseline: hai phương pháp tensor/lan truyền là DISMO và FluxCube, năm mô hình deep learning."

### Trang 41 — Kết quả đầy đủ (Table 3)
- **Ý chính:** D-Tracker có MAE tốt nhất trên cả 6 dataset, mọi L_f; tốt hơn tới 57% (Covid-19, L_f = 7).
- **Lời dẫn:** "Đây là bảng gốc của paper. Chỉ cần nhìn cột D-Tracker: MAE thấp nhất ở mọi dòng. Theo paper, deep learning học offline nên không kịp theo khi xu hướng đổi; DISMO bỏ qua phụ thuộc giữa các vùng. Đây là số do paper báo cáo, không phải của nhóm."

### Trang 42 — Tốc độ
- **Ý chính:** Thời gian mỗi bước phẳng theo độ dài luồng; nhanh nhất, tới 8.0×.
- **Lời dẫn:** "Hình trái: thời gian mỗi lần cập nhật của D-Tracker gần như phẳng theo thời gian; các gai nhỏ là lúc RankUpdate chạy. DISMO chậm dần, FluxCube rất chậm vì phải huấn luyện lại. Hình phải: D-Tracker nhanh nhất, tới 8 lần."

### Trang 43 — Đọc được câu chuyện lan truyền
- **Ý chính:** Đọc hình theo ba tầng: W(core), W(loc)/W(key), hướng lan từ 𝒟.
- **Lời dẫn:** "Đây là điểm mà deep learning không làm được. Hàng trên là các chuỗi ẩn, hàng giữa là bản đồ nhóm vùng và bảng nhóm từ khóa, hàng dưới là hướng lan. Giai đoạn 2010–2011, Galaxy tăng mạnh ở Đông Nam Á và Nam Mỹ. Giai đoạn 2019–2021, quan tâm tới iPhone lan từ Mỹ, châu Âu, Trung Quốc sang phần còn lại."

### Trang 44 — Ablation
- **Ý chính:** Bỏ từng thành phần thì MAE tệ đi trên dataset có mẫu tương ứng.
- **Lời dẫn:** "Bỏ khuếch tán thì VoD tệ đi gần 17%. Bỏ mùa vụ thì Device tệ đi 12%. Bỏ RankUpdate thì VoD tệ đi gần 19%. Dataset nào không có mẫu nào thì thành phần đó không giúp, ví dụ Language gần như không có lan truyền."

### Trang 45 — Kết quả nhóm reproduce
- **Ý chính:** Số của nhóm sát với paper; MAE chênh 0 đến 0.07 (×10⁻²), luôn bằng hoặc cao hơn một chút.
- **Lời dẫn:** "Nhóm chạy lại bằng code gốc của tác giả. MAE của nhóm rất sát paper: Language trùng hẳn, chênh nhiều nhất là VoD 0.07. RMSE cũng tương tự. Mỗi dataset chạy mất 14 đến 62 phút."
- **Nếu bị hỏi vì sao lệch:** script của tác giả dùng init=0 (kích thước cố định), còn paper mô tả init=1 (chọn bằng MDL); Covid-19 dùng chu kỳ mùa vụ 52 dù dữ liệu theo ngày (xem report).

### Trang 46 — Ưu điểm và hạn chế
- **Ý chính:** Ưu điểm: interpretable, automatic, scalable, nén mạnh. Hạn chế: lan truyền chỉ giữa nhóm vùng; phụ thuộc giả định lan truyền; số hạng phản ứng dạng hàm mũ.
- **Lời dẫn:** "Ba ưu điểm đúng như mục tiêu ban đầu. Hạn chế theo nhận xét của nhóm: lan truyền chỉ được mô hình giữa các nhóm vùng, chưa có giữa các nhóm từ khóa khác nhau; mô hình dựa trên giả định lan truyền, dữ liệu không theo quy luật đó thì không hợp; và số hạng phản ứng tăng giảm theo hàm mũ nên dự báo xa có thể quá lớn hoặc triệt tiêu về 0."

---

## Chương 5 — Demo

### Trang 47 — Chương 05
- **Lời dẫn:** "Cuối cùng, nhóm chạy D-Tracker trên dữ liệu của nhóm."

### Trang 48 — Nền tảng demo
- **Ý chính:** Nền tảng chạy đúng vòng lặp streaming của paper trên dataset của paper và của nhóm; lưu kết quả từng bước để phát lại.
- **Lời dẫn:** "Nền tảng demo có các màn hình: tổng quan (bản đồ, dự báo, phát lại từng bước stream) và bên trong mô hình (ba thành phần, W(core), quyết định MDL, ma trận A và 𝒟). Ngoài dataset của paper, nhóm thêm dữ liệu không khí Việt Nam, mức quan tâm dịch bệnh, crypto và mua sắm."

### Trang 49 — Demo 1: Mức quan tâm dịch bệnh toàn cầu
- **Ý chính:** 9 bệnh × 48 nước × 495 tuần, cùng dạng với dữ liệu của paper; mùa cúm ngược pha giữa Bắc và Nam bán cầu.
- **Lời dẫn:** "Dataset này có đúng dạng từ khóa × địa điểm × thời gian như paper. Điểm thú vị: phần lớn Bắc bán cầu tìm 'cúm' nhiều nhất vào tháng 12 đến 2, còn Nam bán cầu vào tháng 3 đến 6. Mùa vụ ngược pha giữa các nhóm nước, đúng loại cấu trúc mà thành phần mùa vụ và W(loc) cần bắt được."

### Trang 50 — MDL tự phát hiện thời điểm COVID-19
- **Ý chính:** Lần đổi mô hình đầu tiên là 01/03/2020; 4 lần đổi trong 12 tháng sau đó.
- **Lời dẫn:** "Chạy bằng code gốc của tác giả: 87 bước stream, 10 lần đổi mô hình. Lần đổi đầu tiên rơi đúng 01/03/2020, khi COVID bùng phát và hành vi tìm kiếm cúm thay đổi hẳn. Không ai đặt ngưỡng; MDL tự quyết định."

### Trang 51 — Mô hình đọc ra gì? (regime cuối)
- **Ý chính:** W(key) gom bệnh thành 3 nhóm (cúm, sốt xuất huyết, mpox); W(loc) tách 40 nước và 8 nước nhiệt đới; A và 𝒟 cho biết nhóm nào tăng, giảm, lan.
- **Lời dẫn:** "Ở giai đoạn cuối, mô hình tự gom: nhóm cúm (kèm thủy đậu, sởi, ho gà), sốt xuất huyết, mpox. Nhóm nước: một bên 40 nước, bên kia 8 nước nhiệt đới như Indonesia, Thái Lan, Ấn Độ. Đọc ma trận A để biết nhóm nào đang tăng hay giảm ở vùng nào, và 𝒟 để biết hướng lan." (Đọc số trực tiếp trên slide.)

### Trang 52 — Đánh giá: D-Tracker so với baseline
- **Ý chính:** Trên dataset này, D-Tracker **không thắng**: DeepAR, PatchTST và các baseline đơn giản (lặp lại cùng kỳ năm trước, trung bình cửa sổ) có MAE thấp hơn.
- **Lời dẫn:** "Nhóm đánh giá trung thực. Trên dữ liệu dịch bệnh, MAE của D-Tracker khoảng 2.0, trong khi DeepAR và PatchTST khoảng 1.4–1.5, và cách đơn giản 'lặp lại cùng kỳ năm trước' cũng khoảng 1.5–1.7. Lý do: mùa cúm rất đều đặn nên baseline mùa vụ đã rất mạnh, còn số hạng tăng trưởng hàm mũ khiến dự báo xa dễ lệch. Ablation: bỏ mùa vụ thì sai số tăng rõ, còn bỏ khuếch tán hay RankUpdate gần như không đổi, tức trên dữ liệu này lan truyền không đóng góp nhiều."
- **Lưu ý:** baseline chạy với ngân sách rút gọn; DISMO phân kỳ phải cắt về [0, 1]. Đây là số của nhóm, không phải của paper.

### Trang 53 — Demo 2: Chất lượng không khí 63 tỉnh Việt Nam
- **Ý chính:** Bản theo giờ: D-Tracker tốt hơn cách giữ giá trị cuối ở 123/160 bước. Bản theo tuần: thua nhẹ các baseline đơn giản. Mô hình tự tách O₃ và gom tỉnh thành cụm hợp lý.
- **Lời dẫn:** "Dữ liệu theo giờ, cập nhật trực tiếp: MAE của D-Tracker 4.64, tốt hơn cách giữ giá trị cuối (5.46). Bản theo tuần thì D-Tracker thua nhẹ. Điều đáng chú ý là mô hình tự tách O₃ ra khỏi các chất khác, và O₃ đúng là chất thứ cấp sinh ra từ phản ứng quang hóa. Các tỉnh được gom thành đồng bằng sông Hồng, cụm ven biển và cụm TP.HCM–Bình Dương–Đồng Nai."
- **Lưu ý:** dữ liệu CAMS là dữ liệu mô hình hóa, không phải số đo trạm, và là nồng độ chứ không phải mức quan tâm.

### Trang 54 — Cảm ơn / Q&A
- **Lời dẫn:** "Nhóm xin cảm ơn thầy và các bạn đã lắng nghe. Phần chi tiết toán học nằm ở phụ lục. Nhóm sẵn sàng nhận câu hỏi."

---

## Phụ lục (chỉ dùng khi được hỏi)

### Trang 55 — Phụ lục
- Mục lục: A1 mode product, A2–A3 các thuật toán.

### Trang 56 — A1. Mode product và unfolding
- **Khi được hỏi "×key nghĩa là gì":** mode product phóng chiều keyword từ d_k lên k; trải tensor thành ma trận thì nó chỉ là phép nhân ma trận. Ô (u, v, t) bằng tổng có trọng số các chuỗi ẩn.

### Trang 57 — A2. Algorithm 2: ModelEstimation
- **Khi được hỏi khởi tạo:** STL tách trend và mùa vụ; PARAFAC trên phần mùa vụ cho S(·); NTD trên phần trend cho W(key), W(loc). Độ phức tạp O(d_k d_l² + k d_k + l d_l), không phụ thuộc độ dài luồng.

### Trang 58 — A3. ModelUpdate và RankUpdate
- **Khi được hỏi vì sao chỉ đổi ±1:** giả định cấu trúc tối ưu thay đổi từ từ, nên không phải grid search lại toàn bộ; đây là nguồn của các "gai" thời gian ở trang 42.

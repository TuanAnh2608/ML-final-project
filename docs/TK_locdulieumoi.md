# Tổng kết thay đổi Pipeline Tiền xử lý Dữ liệu (`new_data_filter_2.py`)

Tài liệu này tóm tắt toàn bộ các điểm đã thay đổi giữa **pipeline cũ** (nhiều file rời rạc) và **pipeline mới hợp nhất** (`new_data_filter_2.py`), kèm theo lý do kỹ thuật và nghiệp vụ cho từng thay đổi để phục vụ việc cập nhật báo cáo và bảo vệ đồ án.

---

## 1. Kiến trúc Pipeline & Chống rò rỉ dữ liệu (Data Leakage)

| Hạng mục | Bản cũ | Bản mới (`new_data_filter_2.py`) | Lý do thay đổi |
| :--- | :--- | :--- | :--- |
| **Thứ tự thực thi** | Gom nhóm `Country`, lọc `Language`, điền khuyết và tính ngưỡng chia nhãn **trước** khi chia Train/Test. | Đảo thành 3 giai đoạn khép kín:<br>1. **Giai đoạn A (Stateless):** Lọc quy tắc cố định.<br>2. **Giai đoạn B:** Chia Train/Test ngay lập tức.<br>3. **Giai đoạn C (Stateful):** Mọi bước học tham số (`.fit()`) chỉ chạy trên `Train`, sau đó `.transform()` sang `Test`. | Khóa chặt hoàn toàn rò rỉ dữ liệu (Data Leakage). Đảm bảo phân phối của tập `Test` không ảnh hưởng tới việc chọn đặc trưng, tính ngưỡng lương, điền khuyết hay chuẩn hóa. |
| **Cấu trúc mã nguồn** | Tách rời nhiều file script trung gian. | Hợp nhất toàn bộ vào 1 file duy nhất, tự động xuất kèm `pipeline_artifacts.json`. | Dễ kiểm soát, tái lập kết quả (reproducible) cho cả 3 tỷ lệ chia (`80/20`, `70/30`, `60/40`) và lưu vết đầy đủ tham số để trích dẫn trong báo cáo. |

---

## 2. Lọc dữ liệu & Ràng buộc logic (Giai đoạn A)

| Hạng mục | Bản cũ | Bản mới | Lý do thay đổi |
| :--- | :--- | :--- | :--- |
| **Cận trên lương (`ConvertedCompYearly`)** | Lọc cứng trong khoảng `\$3,000 – \$1,000,000`. | Chỉ giữ cận dưới `SALARY_MIN_USD = 3_000.0`, **bỏ hoàn toàn cận trên** (`SALARY_MAX_USD`). | Ngăn lỗi nhập liệu (lương `0`, `1`, `100` USD/năm) ở đầu dưới nhưng không làm mất các mẫu thu nhập cao hợp lệ ở đầu trên (nhất là khi các mẫu này vẫn nằm ở lớp `2: High`). |
| **Ràng buộc `WorkExp <= YearsCode`** | Xóa các dòng có `WorkExp > YearsCode`. | **Bỏ ràng buộc này**, chỉ kiểm tra `>= 0` và không vượt trần theo độ tuổi (`Age`). | Hỗ trợ thực tế cho nhóm lập trình viên **chuyển ngành** (có kinh nghiệm làm việc tích lũy trước khi chuyển sang viết code chuyên nghiệp). |
| **Lọc `DevType`** | Chỉ loại `"Student"`. | Loại thêm `"Academic researcher"` và `"Retired"` (`DEVTYPE_DROP_VALUES`). | Giữ tập dữ liệu tập trung đúng vào nhóm lập trình viên đang làm việc thương mại trong tổ chức. |
| **Kiểm định tính đại diện** | Không có. | Tích hợp `run_representativeness_check()` (Chi-squared / Cramér's V cho biến phân loại, KS-test cho biến số). | Đánh giá rủi ro chệch mẫu (Selection Bias) giữa tập giữ lại và tập bị loại, giúp đóng khung phạm vi kết luận của bài toán chặt chẽ hơn. |

---

## 3. Gom nhóm `Country` & Chia nhãn mục tiêu (`Salary_Class`)

| Hạng mục | Bản cũ | Bản mới | Lý do thay đổi |
| :--- | :--- | :--- | :--- |
| **Nguồn phân loại thu nhập** | Dùng danh sách tự định nghĩa (`high_income_small`). | Bắt buộc đọc từ file khách quan **`world_bank_income_fy27.csv`** (theo GNI 2025 của World Bank), chuẩn hóa 24 tên quốc gia lệch (`COUNTRY_REPLACE`) và gán mặc định `"Taiwan": "HighIncome"`. | Tăng tính khách quan học thuật, đồng bộ năm số liệu với khảo sát Stack Overflow 2025. |
| **Ngưỡng giữ quốc gia riêng** | Đếm cứng `>= 100` dòng trên toàn bộ tập dữ liệu. | Lọc theo tỷ lệ **`COUNTRY_MIN_FREQ = 0.008` (0.8% tập Train)**; các nước còn lại gom thành 2 nhóm `Other_HighIncome` và `Other`. | Ngưỡng tỷ lệ tự co giãn nhất quán khi đổi tỷ lệ chia Train/Test (`80/20`, `70/30`, `60/40`) và không gây Data Leakage. |
| **Stratify khi chia Train/Test** | Chia thông thường. | Stratify theo bậc thu nhập World Bank của `Country` (`wb_map`). | Đảm bảo phân bố các nhóm kinh tế đồng đều giữa `Train` và `Test` mà không đụng tới nhãn lương. |
| **Ngưỡng chia 3 lớp lương** | Cắt theo phân vị toàn cục trên toàn bộ dữ liệu. | Tính `q33` / `q67` toàn cầu **chỉ trên `y_train_raw`**, sau đó áp cặp ngưỡng đó sang cả `Train` và `Test`. | Đúng quy tắc chống rò rỉ dữ liệu ở bước tạo nhãn mục tiêu. |

---

## 4. Mã hóa đặc trưng & Xử lý khuyết thiếu (Missing Values)

| Hạng mục | Bản cũ | Bản mới | Lý do thay đổi |
| :--- | :--- | :--- | :--- |
| **`EdLevel` (Bằng cấp)** | Ordinal Encoding (`0, 1, 2, 3...`). | **One-Hot Encoding**, gán `NaN` thành `"Unknown"`. | Hệ thống bằng cấp giữa các quốc gia không đồng nhất và học vị cao (như PhD) không đồng nghĩa tuyến tính với lương cao hơn. Tránh áp đặt thứ bậc giả tạo. |
| **`PurchaseInfluence`** | Ordinal (`0, 1, 2`) và điền `Mode` (mâu thuẫn giữa code và báo cáo). | **One-Hot Encoding** với 5 nhãn thực tế của bộ dữ liệu 2025, gán `NaN` thành `"Unknown"`. | Khớp 100% giá trị thực tế trong `results.csv`, tránh ép thứ bậc giả tạo và xóa bỏ mâu thuẫn điền `Mode`. |
| **`AISelect`** | Mã hóa số thứ tự `0..3`. | Nhãn chữ + **One-Hot Encoding**, gán `NaN` thành `"Unknown"`. | Giữ nguyên trạng thái "không trả lời" thành một cột độc lập, không bị ép vào một mức độ sử dụng AI cụ thể. |
| **`RemoteWork`** | One-Hot nhưng điền `NaN` bằng `Mode` trên Train. | **One-Hot Encoding**, gán `NaN` thành `"Unknown"`. | **Đồng bộ hoàn toàn** quy tắc xử lý `NaN` trên cả 4 cột One-Hot (`EdLevel`, `PurchaseInfluence`, `AISelect`, `RemoteWork`). Không ép người bỏ trống vào nhóm đa số (`Remote` / `Hybrid`). |
| **`ICorPM`** | Mã hóa nhị phân `0/1`, điền `Mode`. | **Giữ nguyên** nhị phân `0/1`, chỉ còn duy nhất cột này nằm trong `mode_cols` để điền `Mode` trên Train. | Hợp lý vì `ICorPM` là biến nhị phân đơn cột (không One-Hot thành nhiều cột). |
| **`Age`** | Gộp `55+` và mã hóa thứ tự `0..4`. | Chuyển sang **trung điểm tuổi thực tế** (`16.0, 21.0, 29.5, 39.5, 49.5, 59.5, 70.0`). | Giữ đúng khoảng cách số học giữa các nhóm tuổi khi đưa vào mô hình tuyến tính và `StandardScaler`. |
| **8 cột đếm `*_count`** | Giữ lại 8 cột đếm (`Lang_count`, `DB_count`, ..., `AI_count`) và tách thêm nhánh file riêng `*_nb_*`. | **Loại bỏ triệt để** toàn bộ 8 cột `*_count` và xóa nhánh xuất riêng `NB-clean`. | Các cột `*_count` được tính trực tiếp từ Multi-hot nên gây trùng lặp thông tin / đa cộng tuyến (vi phạm nặng giả định độc lập có điều kiện của Naive Bayes). Bộ xuất chuẩn hiện đã sạch hoàn toàn để dùng chung cho mọi mô hình. |

---

## 5. Chuẩn hóa (`StandardScaler`) & Đặt tên file đầu ra

| Hạng mục | Bản cũ | Bản mới | Lý do thay đổi |
| :--- | :--- | :--- | :--- |
| **Phạm vi áp dụng `StandardScaler`** | Scale **toàn bộ** cột (bao gồm cả biến One-Hot / Multi-hot `0/1`). | Dùng `ColumnTransformer`: **CHỈ scale 5 biến số liên tục/thứ bậc** (`Age`, `YearsCode`, `WorkExp`, `OrgSize`, `ToolCountWork`), **giữ nguyên `0/1`** cho toàn bộ biến nhị phân. | Tránh Z-score phóng đại các biến nhị phân hiếm (tần suất `1%` có `std ≈ 0.1`, khi scale sẽ vọt lên `≈ 9.9`), làm méo khoảng cách Euclid và phá hỏng hướng phương sai của PCA. |
| **Đặt tên file đầu ra** | `X_train_60.csv`, `X_train_60_scaled.csv`... | Xuất 4 phiên bản rõ ràng: `*_unscaled.csv`, `*_scaled.csv`, `*_pca.csv`, `*_lda.csv` cùng `y_train_*.csv`, `y_test_*.csv`, `pipeline_artifacts.json`. | Phân biệt rạch ròi giữa bản chưa chuẩn hóa (`_unscaled`) và bản đã chuẩn hóa (`_scaled`), tránh nạp nhầm file khi chạy các mô hình khác nhau (SVM, Softmax, Naive Bayes, PCA, LDA). |
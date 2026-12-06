# Báo cáo Kỹ thuật: Tiền xử lý, Giảm chiều Giá trị & Chia tập Dữ liệu (Bước 5 & 6)

## 1. Tổng quan & Mục tiêu
Giai đoạn này xử lý tập dữ liệu đã làm sạch sơ bộ (`filtered_data.csv`, gồm $16.050$ mẫu $\times$ $24$ cột) từ khảo sát **Stack Overflow Annual Developer Survey 2025** nhằm chuẩn bị ma trận đặc trưng dạng số hoàn chỉnh cho bài toán phân loại mức thu nhập hằng năm (`Low` / `Medium` / `High`) và bài toán phân cụm.

Kiến trúc xử lý được tách thành 2 bước độc lập nhằm cân bằng giữa **khả năng nén chiều dữ liệu** và **nguyên tắc chống rò rỉ dữ liệu (Data Leakage)**:
* **Bước 5 (`5_reduce_values.py`):** Thực hiện các biến đổi độc lập trên từng dòng (stateless), gom nhóm đặc trưng theo ngữ nghĩa và tần suất, trích xuất biến đếm, đồng thời xuất cấu hình ánh xạ ra file `encoding_config.json`.
* **Bước 6 (`6_train_test.py`):** Thực hiện chia tập `Train/Test` (70/30) trước, sau đó mới học các tham số phụ thuộc phân phối (stateful) trên tập `Train` để tạo nhãn mục tiêu, điền giá trị thiếu và đồng bộ schema sang tập `Test`.

---

## 2. Những công việc đã thực hiện & Giải thích lý do

### 2.1. So sánh và lựa chọn chiến lược mã hóa
Qua đối chiếu giữa hai hướng tiếp cận:
1. **Multi-hot / One-hot nguyên bản toàn bộ giá trị (`other_encode.md`):** Bung toàn bộ mọi hạng mục thành hàng trăm cột nhị phân rời rạc và giữ nguyên `NaN`.
2. **Gom nhóm rút gọn theo miền kiến thức kết hợp quản lý Schema (`5_reduce_values.py` + `encoding_config.json`):**

Nhóm quyết định lựa chọn **hướng thứ 2** kết hợp cơ chế kiểm soát schema của hướng 1 vì các lý do sau:
* **Phù hợp với các thuật toán học máy của đề tài:** Các thuật toán dự kiến sử dụng (Logistic Regression, SVM, KNN, Naive Bayes, K-Means) dễ gặp hiện tượng *lời nguyền số chiều (Curse of Dimensionality)* nếu dữ liệu quá thưa (sparse). Việc gom nhóm giúp nén số chiều về mức cô đọng (~150–160 cột) nhưng vẫn giữ được tín hiệu chính.
* **Bảo toàn tính thứ bậc (Ordinality):** Các biến như `Age`, `EdLevel`, `OrgSize`, `PurchaseInfluence`, `AISelect` được ánh xạ sang số nguyên tăng dần ($0, 1, 2, \dots$), giúp mô hình tuyến tính nắm bắt trực tiếp mối quan hệ cấp bậc với thu nhập thay vì chia cắt thành các cột độc lập.
* **Khả năng tái lập (Reproducibility):** Toàn bộ từ điển ánh xạ, ngưỡng lọc và danh sách cột chuẩn được lưu vào `encoding_config.json` và `split_artifacts.json`, đảm bảo các thành viên làm nhánh Phân loại và Phân cụm dùng chung một chuẩn dữ liệu.

### 2.2. Tinh chỉnh phân nhóm cột chọn nhiều (Multi-select) theo phân phối tần suất thực tế
Đối với 7 cột chọn nhiều công nghệ (`Database`, `Platform`, `Webframe`, `DevEnvs`, `OpSysProfessional`, `OfficeStackAsync`, `AIModels`), thay vì chỉ gộp theo nhóm chức năng thuần túy, nhóm đã phân tích bảng tần suất thực tế trên toàn tập dữ liệu để tránh hiện tượng **công nghệ quá phổ biến (40%–70%) "nuốt chửng" tín hiệu của công nghệ ngách (< 5%)** khi gộp chung một cột nhị phân:

* **Nguyên tắc phân tầng:**
  * Các công nghệ đầu bảng có tỷ lệ xuất hiện lớn (thường $> 15\%–20\%$) được **tách thành cột độc lập** để giữ độ phân giải cao (ví dụ: `PostgreSQL` $46.76\%$, `Docker` $59.52\%$, `AWS` $36.64\%$, `Kubernetes` $25.65\%$, `Node.js` $35.79\%$, `React` $34.65\%$, `VS Code` $63.01\%$, `Cursor` $15.70\%$, `GitHub` $71.90\%$, `OpenAI GPT` $42.84\%$, `Claude Sonnet` $23.74\%$).
  * Các công nghệ có cùng hệ sinh thái và tần suất trung bình/thấp được **gom thành các nhóm cân bằng** (tỷ lệ xuất hiện sau gộp đạt khoảng $10\%–30\%$), ví dụ: `DB_DataWarehouse_OLAP` (BigQuery, Snowflake, DuckDB...), `Plat_IaC_Observability` (Terraform, Prometheus, Ansible...), `IDE_AI_Emerging` (Claude Code, Windsurf, Cline, Aider...), `AI_OpenWeights_China` (DeepSeek, Llama, Mistral, Qwen...).
  * Tạo thêm **biến đếm số lượng công nghệ (`*_count`)** cho từng nhóm (`Lang_count`, `DB_count`, `Plat_count`, `Web_count`, `IDE_count`, `OS_count`, `Office_count`, `AI_count`) nhằm giữ lại thông tin về độ rộng kỹ năng của lập trình viên ngay cả sau khi đã gộp nhóm.
* **Xử lý riêng cho `LanguageHaveWorkedWith`:** Lọc các ngôn ngữ có tần suất $\ge 3\%$ (`0.03`) thành các cột riêng và gộp toàn bộ ngôn ngữ hiếm ($< 3\%$) vào `Lang_Other`. Việc thực hiện bước này ở File 5 giúp toàn bộ khâu trích xuất đặc trưng khép kín, tránh phải xử lý các ngôn ngữ cực hiếm (chỉ vài mẫu) phát sinh lệch cột khi chia Train/Test.

### 2.3. Tách ranh giới Stateless / Stateful để chống rò rỉ dữ liệu (Data Leakage)
Một cải tiến quan trọng trong pipeline là **trì hoãn toàn bộ các phép tính phụ thuộc vào phân phối dữ liệu sang File 6 (`6_train_test.py`)** sau khi đã chia `Train/Test` (70/30):
1. **Chia tập trước khi tạo nhãn mục tiêu:** Giữ nguyên cột số `ConvertedCompYearly` qua File 5. Tại File 6, dùng phân vị tạm thời chỉ để làm tham số `stratify` khi chia `train_test_split`, sau đó tính ngưỡng chia 3 phần bằng nhau (tertile) **duy nhất trên `y_train`** (`pd.qcut(..., retbins=True)`) rồi dùng `pd.cut` áp ngưỡng đó sang `y_test`. Cách làm này đảm bảo thông tin phân phối lương của tập kiểm thử không bị rò rỉ vào quá trình định nghĩa nhãn.
2. **Điền giá trị thiếu (`NaN`) theo tập Train:**
   * `YearsCode`: Điền bằng giá trị trung vị (`median`) theo từng nhóm `Age` tính trên `X_train`.
   * Các biến số/thứ bậc (`EdLevel`, `OrgSize`, `ToolCountWork`, `AISelect`): Điền `median` của `X_train`.
   * Các biến phân loại/nhị phân (`ICorPM`, `PurchaseInfluence`, `RemoteWork`): Điền giá trị xuất hiện nhiều nhất (`mode`) của `X_train`.
3. **Đồng bộ cấu trúc cột sau One-hot:** Cột `RemoteWork` sau khi điền `mode` được mã hóa One-hot trên từng tập và dùng `X_test.reindex(columns=X_train.columns, fill_value=0)` để khóa chặt thứ tự và số lượng cột đầu ra.

---

## 3. Đánh giá Ưu điểm và Nhược điểm

### 3.1. Ưu điểm
* **Chống rò rỉ dữ liệu chặt chẽ:** Các tham số thống kê quan trọng nhất (ngưỡng phân lớp lương, trung vị theo độ tuổi, mode điền khuyết) đều chỉ được học từ tập huấn luyện, phản ánh đúng năng lực tổng quát hóa của mô hình trên dữ liệu mới.
* **Cân bằng tốt giữa số chiều và lượng thông tin:** Giảm đáng kể độ thưa so với one-hot toàn bộ, giúp các mô hình nhạy cảm với không gian nhiều chiều (SVM, KNN, K-Means) hội tụ nhanh và ổn định hơn, trong khi vẫn giữ nguyên được các công nghệ đầu bảng có tác động mạnh tới mức lương.
* **Tăng cường đặc trưng giàu ý nghĩa (Feature Engineering):** Bổ sung các biến đếm (`*_count`) và tách riêng nhóm quốc gia thu nhập cao ít mẫu (`Other_HighIncome`) giúp mô hình nắm bắt được cả chiều sâu lẫn chiều rộng hồ sơ năng lực của lập trình viên.
* **Tính minh bạch và dễ bảo trì:** Việc tách biệt rõ File 5 (biến đổi đặc trưng) và File 6 (chia tập & gán nhãn) kèm file cấu hình JSON giúp dễ dàng thử nghiệm các kịch bản khác nhau (như đổi tỷ lệ chia 80/20 hoặc áp dụng PCA) mà không cần chạy lại toàn bộ quy trình từ dữ liệu thô.

### 3.2. Nhược điểm & Hạn chế cần lưu ý trong báo cáo
* **Tính chủ quan trong việc gom nhóm thủ công:** Danh sách các nhóm công nghệ (`db_groups`, `plat_groups`, `ai_groups`...) được xây dựng dựa trên kiến thức chuyên ngành và quan sát tần suất của nhóm nghiên cứu. Một số công cụ đa năng (ví dụ `Supabase` vừa là Database vừa là Platform BaaS) có thể mang ngữ nghĩa chồng lấn giữa các nhóm.
* **Mất thông tin chi tiết bên trong các nhóm gộp:** Khi gom các công nghệ tầm trung/thấp vào một cột nhị phân chung (ví dụ `IDE_AI_Emerging` hoặc `DB_DataWarehouse_OLAP`), mô hình sẽ coi việc sử dụng các công cụ trong cùng nhóm có trọng số như nhau, làm mất đi sự khác biệt tinh tế giữa từng công cụ riêng lẻ.
* **Rò rỉ nhỏ không đáng kể ở ngưỡng lọc ngôn ngữ (`0.03`):** Ngưỡng tần suất $3\%$ của `LanguageHaveWorkedWith` được tính trên toàn tập $16.050$ mẫu trước khi chia Train/Test để đơn giản hóa pipeline. Tuy nhiên, với kích thước mẫu lớn ($> 480$ mẫu cho ngưỡng $3\%$), sự chênh lệch tần suất giữa toàn tập và tập Train là rất nhỏ và hầu như không ảnh hưởng tới kết quả đánh giá mô hình.
* **Diễn giải giá trị `0` ở các cột Multi-select:** Trong dữ liệu khảo sát gốc, giá trị `NaN` ở các cột `*HaveWorkedWith` bao gồm cả người không sử dụng lẫn người bỏ qua câu hỏi. Việc thay `NaN` bằng chuỗi rỗng trước khi tách chuỗi khiến hai đối tượng này đều được mã hóa thành vector `0`.
# So sánh phương pháp rút gọn tên & Encoding 12 cột đầu tiên

* **Hướng 1 (TH):** Tập trung chuẩn hóa nhãn chuỗi ngắn gọn, giữ trạng thái đặc biệt (`Unknown`, `Solo`, `Other`), phân tích ưu/nhược điểm từng phép biến đổi để phục vụ trực quan hóa (EDA) và thiết kế quy tắc encoding trước khi biến đổi số. Chưa encoding.

* **Hướng 2 (TA):** Lọc đối tượng nhiễu, gộp nhóm theo tần suất/ngữ nghĩa nghề nghiệp và mã hóa trực tiếp sang số thứ tự hoặc biến nhị phân (`0/1`) phục vụ huấn luyện mô hình.

---

## 1. Bảng đối chiếu chi tiết trên 12 cột đầu

| \# | Cột | Hướng 1 | Hướng 2  |
| :---: | :--- | :--- | :--- |
| 1 | **`Age`** | Rút gọn thành 6 nhãn chuỗi (`18-24y` $\rightarrow$ `65+y`), chưa ánh xạ số trong hàm mẫu. | Gộp hai nhóm tuổi cao (`55-64` và `65+`) thành 1 nhóm (`55 years or older`), sau đó **Ordinal Encoding** trực tiếp sang `0–4`. |
| 2 | **`EdLevel`** | Rút gọn 8 nhãn chuỗi (`Primary` $\rightarrow$ `Professional` và giữ riêng nhãn `Other`), giữ `NaN` để xử lý sau. | **Ordinal Encoding** sang `0–5` (gộp `Primary` và `Secondary` thành `0`); chuyển `"Other (please specify):"` thành `NaN` để điền `median` (`= 3`) sau khi chia `train`/`test` nhằm giữ giá trị nguyên. |
| 3 | **`WorkExp`** | Ép kiểu `float64`, đề xuất chuẩn hóa (`RobustScaler` / `StandardScaler`) sau khi chia `train`/`test`. | Giữ nguyên dạng số gốc trong bảng dữ liệu xử lý; chuẩn hóa thang đo ở bước huấn luyện mô hình. |
| 4 | **`YearsCode`** | Ép kiểu `float64`, giữ `NaN` (39 dòng) để điền khuyết và chuẩn hóa sau khi chia `train`/`test`. | Giữ nguyên dạng số và `NaN` (`39` dòng); sau khi chia tập điền `median` theo từng nhóm `Age` (kèm fallback `median` toàn cục). |
| 5 | **`DevType`** | Rút gọn tên 13 vai trò (`>= 1%`), gộp phần còn lại (kể cả `NaN` do `.fillna("Other")`) thành chuỗi `"Other"`; chưa One-Hot trong hàm mẫu. | **Xóa các dòng `"Student"`**; gom 22 vai trò chi tiết về 10 nhóm chức năng (`Full-stack`, `Back-end`, `Architect`, `Data/AI`, `Desktop/Enterprise`, `Front-end`, `Management`, `DevOps/Infra`, `Embedded`, `Mobile`), phần còn lại thành `"Other"` rồi **One-Hot (`pd.get_dummies`)** thành các cột `DevType_*`. |
| 6 | **`OrgSize`** | Rút gọn 9 nhãn chuỗi (bao gồm `Solo` cho freelancer và đổi `"I don’t know"` thành `"Unknown"`), giữ `NaN`. | **Xóa 60 dòng freelancer (`"Just me..."`)** để chỉ giữ nhân sự làm công ăn lương (`Employed`); **Ordinal Encoding** `0–6` cho 7 mức quy mô; chuyển `"I don’t know"` thành `NaN` để điền `median` của tập `train` sau split. |
| 7 | **`ICorPM`** | Rút gọn thành nhãn chuỗi `"IC"` và `"PM"`, giữ `NaN` để xử lý sau split. | **Binary Encoding** trực tiếp sang `0` (`IC`) và `1` (`PM`), giữ `NaN` (`218` dòng) để điền `mode` sau split. |
| 8 | **`RemoteWork`** | Rút gọn thành 5 nhãn chuỗi (`Remote`, `HybridFlex`, `HybridOffice`, `Flexible`, `InPerson`), giữ `NaN`. | Rút gọn thành 5 nhãn chuỗi tương đương (`Remote`, `Hybrid_Flexible`, `Hybrid_InPerson`, `Flexible`, `InPerson`), giữ `NaN` (`72` dòng) để điền `mode` và **One-Hot** sau split. |
| 9 | **`PurchaseInfluence`** | Rút gọn thành 5 nhãn chuỗi chi tiết (`No`, `EndorsedNoBuy`, `EndorsedOSS`, `InfluencedTeam`, `InfluencedMajor`), giữ `NaN`. | Gom 5 mức thành **3 bậc thứ tự (`0`, `1`, `2`)** (không mua / có đề xuất nhưng không mua / có đề xuất và có mua), giữ `NaN` (`24` dòng) để điền `mode` sau split. |
| 10 | **`Industry`** | Rút gọn 11 ngành (`>= 2%`), gom nhóm nhỏ và `"Other:"` thành `"Other"` (giữ nguyên `NaN` nhờ `.where()`). | Gom 15 giá trị gốc về 10 nhóm ngành chuẩn (`Software`, `Finance`, `Internet/IT`, `Healthcare`, `Manufacturing/Energy`, `Public/Education`, `Retail`, `Transport`, `Media`, `Other`), gộp cả `NaN` thành `"Other"` rồi **One-Hot** thành các cột `Industry_*`. |
| 11 | **`ToolCountWork`** | Ép kiểu `float64`, giữ `2.379` `NaN` để điền khuyết và chuẩn hóa sau split. | Giữ nguyên dạng số và `NaN` (`2.365` dòng sau lọc); sau split điền `median` của tập `train`. |
| 12 | **`Country`** | Rút gọn tên cứng theo danh sách Top 15 quốc gia (`US`, `UK`, `Germany`...), gộp phần còn lại (và `NaN`) thành `"Other"`. | Chuẩn hóa tên nước, **lọc động theo ngưỡng tần suất `>= 100` dòng**, tách thêm nhóm **`Other_HighIncome`** cho các nước thu nhập cao ít mẫu, phần còn lại vào `Other`, sau đó **One-Hot** thành các cột `Country_*`. |

---

## 2. Phân tích từng trường hợp: Cách làm nào hiệu quả hơn và tại sao?

### Trường hợp 1: Làm sạch & lọc đối tượng khảo sát (`DevType = Student`, `OrgSize = Freelancer`)

* **Cách hiệu quả hơn:** **Hướng 2 **.
* **Lý do:** Mục tiêu của bài toán là phân loại mức lương của nhân sự làm công ăn lương trong tổ chức (`Employed`). Sinh viên (`Student`) và người làm tự do đơn lẻ (`Just me - I am a freelancer...` — 60 dòng) có cơ cấu thu nhập và quy mô tổ chức hoàn toàn khác biệt. Loại bỏ hai nhóm này giúp dữ liệu đồng nhất về đối tượng nghiên cứu và loại bỏ nhiễu ngay từ đầu.

### Trường hợp 2: Gom nhóm & mã hóa thứ bậc (`Age`, `EdLevel`, `OrgSize`, `PurchaseInfluence`)

* **Cách hiệu quả hơn:** **Hướng 2 **.
* **Lý do:**
  * Ở `Age` và `EdLevel`, các nhóm biên (`65+` chỉ có 103 mẫu; `Primary` chỉ có 52 mẫu) có số lượng rất ít; gộp vào nhóm liền kề (`55+` và mức phổ thông `0`) giúp tránh hiện tượng thưa dữ liệu ở hai đầu thang đo mà vẫn bảo toàn trật tự tăng dần.
  * Việc biến `"Other (please specify):"` ở `EdLevel` thành `NaN` và điền `median` (`= 3`, tương đương bậc Cử nhân) sau khi chia tập giúp giữ giá trị nguyên tự nhiên thay vì số thập phân từ trung bình (`~3.008`).
  * Ở `PurchaseInfluence`, gom 5 câu trả lời dài thành 3 mức (`0`: Không, `1`: Có đề xuất nhưng không mua, `2`: Có ảnh hưởng quyết định mua) phản ánh đúng mức độ quyền lực/cấp bậc trong doanh nghiệp và giảm nhiễu câu chữ giữa các lựa chọn gần nghĩa.

### Trường hợp 3: Gom nhóm danh mục nhiều giá trị (`DevType`, `Industry`, `Country`)

* **Cách hiệu quả hơn:** **Hướng 2 ** 
* **Lý do:**
  * **`Country`:** Trong 140+ quốc gia có nhiều nước chỉ có 1 đến vài chục mẫu, nếu One-Hot trực tiếp sẽ tạo ra ma trận rất thưa. Cách 2 dùng ngưỡng động `>= 100` dòng và tách riêng nhóm **`Other_HighIncome`** (Singapore, Nhật Bản, Hàn Quốc, Thụy Sĩ, UAE...) khỏi nhóm `Other` chung là bước xử lý rất đắt giá cho bài toán dự đoán lương. Nếu gộp chung tất cả vào một nhãn `Other` như Hướng 1 sẽ làm mất tín hiệu chênh lệch thu nhập theo khu vực địa lý.
  * **`DevType` & `Industry`:** Hướng 2 gom nhóm theo bản chất nghề nghiệp/ngành (ví dụ gom `AI/ML`, `Data Scientist`, `Data Engineer` thành `Data/AI`; gom `Fintech`, `Banking`, `Insurance` thành `Finance`) giúp giữ lại được cả các vai trò chuyên sâu ít mẫu thay vì đẩy hết vào `Other` như ngưỡng cắt thuần túy `< 1%` hoặc `< 2%` của Hướng 1.

### Trường hợp 4: Xử lý giá trị thiếu (`NaN`) và tính nhất quán giữa Tài liệu – Code

* **Cách hiệu quả hơn:** **Kết hợp nguyên tắc chống rò rỉ dữ liệu của cả hai, đồng thời rà soát tính nhất quán giữa tài liệu mô tả và mã nguồn**.
* **Lý do:**
  * Cả hai hướng đều đúng ở nguyên tắc cốt lõi: **trì hoãn việc điền `median`/`mode` và chuẩn hóa số xuống sau khi chia `train`/`test`** để ngăn chặn rò rỉ dữ liệu (`Data Leakage`). Trong đó, Hướng 2 cụ thể hóa rất tốt chiến lược điền khuyết theo đặc tính từng cột (`YearsCode` điền `median` theo nhóm `Age`; `EdLevel`, `OrgSize`, `ToolCountWork` điền `median`; `ICorPM`, `PurchaseInfluence`, `RemoteWork` điền `mode` rồi mới One-Hot `RemoteWork`).
  * Tuy nhiên, cần lưu ý một số điểm sai lệch nhỏ giữa tài liệu mô tả và code thực thi ở cả hai phía để tránh mất điểm khi nộp bài:
    1. **Ở Hướng 1 :** Hàm mẫu dùng `.map(...).fillna("Other")` cho `DevType` và `Country` nên vô tình gộp cả `NaN` thành `"Other"` trước khi chia tập (khác với cột `Industry` đã dùng `.where()` để bảo toàn `NaN`).
    2. **Ở Hướng 2 :** Trong file markdown ghi kích thước cuối là `15972 x 141` (và ở cột ngoài phạm vi 12 cột đầu như `LanguageHaveWorkedWith` ghi ngưỡng `> 0.3`), trong khi code thực thi `5_reduce_values_2.py` xuất ra `15973 x 141` và dùng ngưỡng `>= 0.03` (`3%`), đồng thời gọi `pd.get_dummies` (One-Hot) cho các biến đơn trị `DevType`, `Country`, `Industry` dù markdown gọi tên là `multi-hot`.

### Trường hợp 5: Tính sẵn sàng cho thuật toán học máy (Softmax Regression, Naive Bayes...)

* **Cách hiệu quả hơn:** **Hướng 2 **.
* **Lý do:** Các thuật toán như Softmax Regression chỉ nhận đầu vào dạng số. Hướng 1 mới dừng ở bước chuẩn hóa chuỗi trung gian (chưa One-Hot và chưa ánh xạ số trong code), trong khi Hướng 2 hoàn thiện trọn vẹn quy trình chuyển đổi sang ma trận số và biến nhị phân (`0/1`), giúp nối trực tiếp sang bước chia tập và huấn luyện mô hình mà không phát sinh bước trung gian thủ công.

---

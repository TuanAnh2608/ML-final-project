# Đánh giá Kết quả Thực nghiệm Mô hình Softmax Regression

**Phạm vi thực nghiệm:** Đánh giá mô hình phân loại đa lớp **Softmax Regression** (Logistic Regression đa thức, bộ tối ưu `lbfgs`, điều chuẩn $L_2$) trên tập dữ liệu Stack Overflow Developer Survey 2025 ($15.973$ mẫu, $3$ phân khúc thu nhập: `0: Thấp`, `1: Trung bình`, `2: Cao`).

Thực nghiệm gồm **hai giai đoạn**:

1. **Đánh giá hệ thống 9 kịch bản trên bộ tiền xử lý chuẩn ($167$ đặc trưng):** kết hợp **3 tỷ lệ chia Train/Test** (`6:4`, `7:3`, `8:2`) với **3 cách biểu diễn không gian đặc trưng**:
   * **`Scaled`:** giữ nguyên $167$ đặc trưng sau `StandardScaler`.
   * **`PCA`:** giữ $95\%$ phương sai tích lũy, nén từ $167$ xuống $134$ chiều.
   * **`LDA`:** chiếu có giám sát xuống tối đa $K - 1 = 2$ thành phần phân biệt tuyến tính.
2. **Đối chiếu với phương án mã hóa mở rộng (nhánh PVTA — $262$ đặc trưng):** chạy tại tỷ lệ `7:3` (`11.181` train / `4.792` test), chuẩn hóa bằng `StandardScaler`, **không giảm chiều**, nhằm đánh giá tác động của chiến lược mã hóa đặc trưng lên cùng một mô hình.

> *Ghi chú:* `Gap = Train Acc − Test Acc` được tính từ giá trị chưa làm tròn nên có thể lệch $\pm 0.0001$ so với hiệu của hai giá trị đã làm tròn trong bảng.

---

## 1. Bảng tổng hợp kết quả (10 kịch bản)

| Kịch bản | Phương pháp biểu diễn | Số chiều | Mẫu Train / Test | Train Acc | Test Acc | Gap | Macro-F1 | F1 Thấp (0) | F1 TB (1) | F1 Cao (2) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `6:4_scaled` | Bộ chuẩn — `Scaled` | 167 | 9.583 / 6.390 | 0.7355 | 0.7261 | +0.0093 | 0.7254 | 0.7849 | 0.6127 | 0.7785 |
| `6:4_PCA` | Bộ chuẩn — `PCA` (95%) | 134 | 9.583 / 6.390 | 0.7307 | 0.7266 | +0.0041 | 0.7252 | 0.7871 | 0.6115 | 0.7771 |
| `6:4_LDA` | Bộ chuẩn — `LDA` | 2 | 9.583 / 6.390 | 0.7242 | 0.7216 | +0.0026 | 0.7210 | 0.7813 | 0.6053 | 0.7763 |
| `7:3_scaled` | Bộ chuẩn — `Scaled` | 167 | 11.181 / 4.792 | 0.7322 | 0.7318 | +0.0004 | 0.7308 | 0.7926 | 0.6195 | 0.7803 |
| `7:3_PCA` | Bộ chuẩn — `PCA` (95%) | 134 | 11.181 / 4.792 | 0.7293 | 0.7295 | −0.0003 | 0.7284 | 0.7902 | 0.6171 | 0.7780 |
| `7:3_LDA` | Bộ chuẩn — `LDA` | 2 | 11.181 / 4.792 | 0.7218 | 0.7270 | −0.0053 | 0.7268 | 0.7851 | 0.6153 | 0.7799 |
| **`8:2_scaled`** | **Bộ chuẩn — `Scaled`** | **167** | **12.778 / 3.195** | **0.7342** | **0.7321** | **+0.0021** | **0.7312** | **0.7926** | **0.6215** | **0.7795** |
| `8:2_PCA` | Bộ chuẩn — `PCA` (95%) | 134 | 12.778 / 3.195 | 0.7312 | 0.7305 | +0.0007 | 0.7295 | 0.7901 | 0.6202 | 0.7784 |
| `8:2_LDA` | Bộ chuẩn — `LDA` | 2 | 12.778 / 3.195 | 0.7218 | 0.7252 | −0.0034 | 0.7247 | 0.7850 | 0.6143 | 0.7748 |
| `7:3_PVTA` | Nhánh PVTA — `Scaled` | 262 | 11.181 / 4.792 | 0.7395 | 0.7298 | +0.0097 | 0.7286 | 0.7913 | 0.6128 | 0.7816 |

---

## 2. Phân tích trên bộ tiền xử lý chuẩn (9 kịch bản)

### 2.1. Khả năng tổng quát hóa và kiểm tra overfitting

* **Không có dấu hiệu overfitting ở cả 9 kịch bản:** `Gap` đều nhỏ hơn $0.01$. Mức cao nhất là $+0.0093$ ($0.93\%$) tại `6:4_scaled`; tại `7:3_scaled`, hai chỉ số gần như trùng khớp ($0.7322$ so với $0.7318$, `Gap` $= +0.0004$).
* **Nhận xét:** với $167$ đặc trưng đã chuẩn hóa thang đo và điều chuẩn $L_2$, các trọng số được ước lượng ổn định, mô hình không học thuộc nhiễu của tập huấn luyện. Ở một số cấu hình (`7:3_PCA`, `7:3_LDA`, `8:2_LDA`), `Gap` âm nhẹ, tức độ chính xác trên tập kiểm thử cao hơn tập huấn luyện — đây là dao động ngẫu nhiên do cách chia dữ liệu, không phải dấu hiệu bất thường.

### 2.2. So sánh `Scaled` với `PCA` và `LDA`

* **`Scaled` ($167$ chiều) so với `PCA` ($134$ chiều, giảm $33$ chiều $\approx 19.8\%$):**
  * Ở `7:3` và `8:2`, `PCA` chỉ làm `Test Accuracy` và `Macro-F1` giảm từ $0.0016$ đến $0.0024$ ($\approx 0.2\%$). Ở `6:4`, `PCA` còn nhỉnh hơn nhẹ ($0.7266$ so với $0.7261$).
  * `PCA` cũng thu hẹp `Gap` ở `6:4` (từ $+0.0093$ xuống $+0.0041$) và ở `8:2` (từ $+0.0021$ xuống $+0.0007$). Như vậy $33$ chiều bị loại chủ yếu là các tổ hợp tuyến tính dư thừa: mô hình gọn hơn khoảng $20\%$ mà gần như giữ nguyên độ chính xác.
* **`Scaled` ($167$ chiều) so với `LDA` ($2$ chiều, nén $98.8\%$ số chiều):**
  * Dù chỉ còn $2$ chiều, `Test Accuracy` vẫn đạt $0.7216$ – $0.7270$ (`Macro-F1` $0.7210$ – $0.7268$), thấp hơn bản gốc khoảng $0.4\%$ – $0.7\%$, tức giữ trên $99\%$ hiệu năng.
  * **Ý nghĩa:** thông tin phân biệt giữa ba nhóm thu nhập tập trung chủ yếu trong một không gian con tuyến tính rất nhỏ. Điều này cho thấy các đặc trưng mang tín hiệu phân loại tuyến tính đáng kể, đồng thời cho phép trực quan hóa dữ liệu trên mặt phẳng 2 chiều mà ít mất mát hiệu năng.

### 2.3. Ảnh hưởng của tỷ lệ chia Train/Test (`6:4` → `7:3` → `8:2`)

* Hiệu năng cải thiện khi tăng lượng dữ liệu huấn luyện:
  * `Scaled`: `Macro-F1` tăng từ $0.7254$ (`6:4`) → $0.7308$ (`7:3`) → **$0.7312$ (`8:2`)**.
  * `PCA`: `Macro-F1` tăng từ $0.7252$ (`6:4`) → $0.7284$ (`7:3`) → **$0.7295$ (`8:2`)**.
* Mức tăng rõ nhất nằm ở bước `6:4` → `7:3` ($+0.0054$ Macro-F1 với `Scaled`); bước `7:3` → `8:2` chỉ tăng $+0.0004$. Với khoảng $11.000$ – $12.800$ mẫu huấn luyện, mô hình tuyến tính đã gần đạt ngưỡng bão hòa, thêm dữ liệu không còn mang lại cải thiện đáng kể.

---

## 3. Phân tích lỗi theo từng phân khúc thu nhập

Xét cấu hình tốt nhất **`8:2_scaled`** ($3.195$ mẫu kiểm thử; đúng $2.339 / 3.195 = 73.21\%$). Cấu hình `7:3_scaled` cho kết quả tương đương (đúng $3.507 / 4.792 = 73.18\%$).

### Ma trận nhầm lẫn `8:2_scaled` ($N_{\text{test}} = 3.195$)

| Thực tế \ Dự đoán | Thấp (0) | Trung bình (1) | Cao (2) | Support | Recall |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Thấp (0)** | **860** | 180 | 26 | 1.066 | 80.68% |
| **Trung bình (1)** | 208 | **652** | 204 | 1.064 | 61.28% |
| **Cao (2)** | 36 | 202 | **827** | 1.065 | 77.65% |
| **Tổng dự đoán** | 1.104 | 1.034 | 1.057 | **3.195** | **Acc: 73.21%** |

### Nhận xét từng nhóm

1. **Lớp `0: Thấp` — nhận diện tốt nhất (`F1 = 0.7926` ở cả `7:3` và `8:2`):** `Recall` $80.68\%$ ($860/1.066$), `Precision` $77.90\%$. Chỉ $26/1.066$ mẫu ($2.44\%$) bị nhầm sang nhóm `Cao`.
2. **Lớp `2: Cao` — nhận diện ổn định (`F1 = 0.7803` ở `7:3`, `0.7795` ở `8:2`):** `Precision` $78.24\%$, `Recall` $77.65\%$ ($827/1.065$). Chỉ $36/1.065$ mẫu ($3.38\%$) bị nhầm sang nhóm `Thấp`.
3. **Lớp `1: Trung bình` — điểm nghẽn chính (`F1 = 0.6195` – `0.6215`):** trong $1.064$ mẫu thực tế, mô hình đúng $652$ ($61.28\%$), nhầm $208$ mẫu ($19.55\%$) sang `Thấp` và $204$ mẫu ($19.17\%$) sang `Cao`.
   * **Nguyên nhân:** nhãn được chia theo ba phân vị đều nhau của biến thu nhập liên tục `ConvertedCompYearly`. Hai lớp biên chỉ chịu sai số ranh giới ở **một phía**, còn lớp `Trung bình` nằm giữa nên chịu sai số từ **cả hai phía** (các mẫu có mức lương sát ngưỡng cắt dưới hoặc ngưỡng cắt trên).

---

## 4. Đối chiếu trên bộ đặc trưng mở rộng (nhánh PVTA — tỷ lệ `7:3`)

### 4.1. Bảng đối chiếu trực tiếp (không giảm chiều)

| Tiêu chí | Bộ chuẩn `7:3_scaled` ($167$ chiều) | Nhánh PVTA `7:3` ($262$ chiều) | Chênh lệch (PVTA − Chuẩn) |
| :--- | :---: | :---: | :---: |
| Số đặc trưng đầu vào | $167$ | $262$ | $+95$ ($+56.9\%$) |
| Train Accuracy | $0.7322$ | $0.7395$ | $+0.0073$ |
| Test Accuracy | $0.7318$ | $0.7298$ | $-0.0020$ |
| `Gap` (Train − Test) | $+0.0004$ | $+0.0097$ | $+0.0093$ |
| Macro-F1 / Weighted-F1 | $0.7308$ / $0.7308$ | $0.7286$ / $0.7286$ | $-0.0022$ / $-0.0022$ |
| F1 lớp `Thấp (0)` | $0.7926$ | $0.7913$ | $-0.0013$ |
| F1 lớp `Trung bình (1)` | $0.6195$ | $0.6128$ | $-0.0067$ |
| F1 lớp `Cao (2)` | $0.7803$ | $0.7816$ | $+0.0013$ |

### 4.2. Ma trận nhầm lẫn `7:3_PVTA` ($N_{\text{test}} = 4.792$)

| Thực tế \ Dự đoán | Thấp (0) | Trung bình (1) | Cao (2) | Support | Recall |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Thấp (0)** | **1.287** | 276 | 35 | 1.598 | 80.54% |
| **Trung bình (1)** | 320 | **959** | 318 | 1.597 | 60.05% |
| **Cao (2)** | 48 | 298 | **1.251** | 1.597 | 78.33% |
| **Tổng dự đoán** | 1.655 | 1.533 | 1.604 | **4.792** | **Acc: 72.98%** |

### 4.3. Nhận xét

* **Hiệu năng tương đương, bộ chuẩn gọn hơn:** dù tăng $95$ đặc trưng, `Test Accuracy` ($72.98\%$) và `Macro-F1` ($0.7286$) của PVTA chỉ thấp hơn khoảng $0.2\%$ so với `7:3_scaled` ($73.18\%$ và $0.7308$). Mức chênh này nhỏ, nên có thể xem hai phương án ngang nhau về chất lượng dự đoán; bộ chuẩn có lợi thế là ít chiều hơn.
* **Khớp tập huấn luyện cao hơn nhẹ:** `Train Accuracy` tăng $+0.73\%$ ($73.95\%$ so với $73.22\%$), kéo `Gap` từ $+0.04\%$ lên $+0.97\%$ (vẫn dưới $1\%$, chưa là overfitting). Với mô hình tuyến tính, $167$ đặc trưng cô đọng đã đủ nắm bắt các tín hiệu chính, việc mở rộng thêm nhiều chiều thưa không đem lại lợi ích trên tập kiểm thử.
* **Phân bố lỗi nhất quán:** hai nhóm biên vẫn được dự đoán tốt (`Thấp`: `F1 = 0.7913`; `Cao`: `F1 = 0.7816`, cao hơn bộ chuẩn $0.0013$), còn sai số tập trung ở lớp `Trung bình` (`F1 = 0.6128`), bị phân tán gần đều về hai phía: `Thấp` $20.04\%$ và `Cao` $19.91\%$.

---

## 5. Kết luận

* **Cấu hình tối ưu:** Softmax Regression đạt kết quả tốt nhất trên bộ chuẩn **`8:2_scaled`** ($167$ đặc trưng) với **`Test Accuracy = 73.21%`** và **`Macro-F1 = 0.7312`**, gần như tương đương `7:3_scaled` (`73.18%` và `0.7308`).
* **Tổng quát hóa:** cả 10 kịch bản đều có `Gap` dưới $1\%$, cho thấy mô hình tuyến tính với điều chuẩn $L_2$ không bị overfitting.
* **Giảm chiều:** `PCA` ($134$ chiều) giữ khoảng $99.7\%$ – $99.8\%$ độ chính xác ở `7:3` và `8:2` trong khi giảm gần $20\%$ số chiều; `LDA` ($2$ chiều) vẫn đạt $72.70\%$ ở `7:3`, cho thấy tín hiệu phân loại tập trung trong một không gian con tuyến tính rất nhỏ.
* **Chiến lược mã hóa đặc trưng:** tại `7:3`, bộ $167$ chiều cho kết quả kiểm thử nhỉnh hơn nhẹ ($+0.20\%$ Accuracy) và `Gap` thấp hơn ($+0.04\%$ so với $+0.97\%$) so với bộ mở rộng $262$ chiều của PVTA. Do chênh lệch nhỏ, kết luận an toàn là tiền xử lý tinh gọn **không làm giảm** hiệu năng và phù hợp hơn với mô hình tuyến tính.
* **Hạn chế còn lại:** lớp `Trung bình` vẫn là điểm yếu chung ở mọi kịch bản (`F1 ≈ 0.61 – 0.62`) do bản chất nhãn chia theo phân vị; đây là giới hạn của bài toán chứ không phải của một cấu hình cụ thể.

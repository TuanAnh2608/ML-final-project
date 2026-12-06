# Đánh giá kết quả phân loại bằng Softmax Regression

**Nội dung:** Chạy và đánh giá mô hình Softmax Regression trên 3 tỷ lệ chia dữ liệu `6:4`, `7:3` và `8:2`.

---

## 1. Tổng hợp kết quả chạy thực nghiệm

Mình sử dụng `StandardScaler` để đưa toàn bộ `144` đặc trưng về cùng thang đo, sau đó huấn luyện `LogisticRegression` (Softmax đa lớp) trên cả 3 bộ dữ liệu đã chia sẵn. Kết quả thu được như sau:

| Tỷ lệ chia | Mẫu Train / Test | Train Accuracy | Test Accuracy | Macro F1 | F1 Lớp 0 (Thấp) | F1 Lớp 1 (Trung bình) | F1 Lớp 2 (Cao) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **6:4** | 9.583 / 6.390 | 0,7316 | **0,7299** | **0,7288** | 0,7839 | 0,6180 | 0,7845 |
| **7:3** | 11.181 / 4.792 | 0,7296 | 0,7302 | 0,7293 | 0,7848 | 0,6196 | 0,7835 |
| **8:2** | 12.778 / 3.195 | 0,7294 | **0,7349** | **0,7342** | **0,7875** | **0,6283** | **0,7868** |

---

## 2. Trường hợp nào tốt nhất? Tại sao?

**Tỷ lệ `8:2` (Train 80% – Test 20%) cho kết quả tốt nhất**, dẫn đầu ở mọi chỉ số với `Test Accuracy = 0,7349` ($73,49\%$) và `Macro F1 = 0,7342`.

Lý do khá dễ hiểu:
* **Có nhiều dữ liệu để học nhất:** Với `12.778` mẫu train trên tổng số `144` đặc trưng, mô hình có đủ mẫu để học trọn vẹn trọng số của từng biến — đặc biệt là các cột nhị phân (`0/1`) về ngôn ngữ lập trình, công cụ hay quốc gia vốn khá thưa dữ liệu.
* **Không bị học vẹt (overfitting):** Độ chính xác trên tập train (`0,7294`) và tập test (`0,7349`) gần như bám sát nhau, cho thấy mô hình khái quát hóa tốt khi gặp dữ liệu mới.
* **Cải thiện được lớp khó:** Nhờ có thêm nhiều mẫu ở vùng chuyển tiếp, điểm F1 của nhóm lương Trung bình (`Lớp 1`) nhích lên `0,6283`, cao hơn hẳn so với mức `0,6180` ở tỷ lệ `6:4`.

---

## 3. Trường hợp nào thấp nhất (tệ nhất)? Tại sao?

**Tỷ lệ `6:4` (Train 60% – Test 40%) cho kết quả thấp nhất**, với `Test Accuracy = 0,7299` ($72,99\%$) và `Macro F1 = 0,7288`.

Nguyên nhân chính là:
* **Dữ liệu huấn luyện ít hơn hẳn:** Tập train chỉ có `9.583` mẫu (ít hơn `8:2` tới `3.195` mẫu). Khi số lượng cột lên tới `144` mà số dòng giảm đi, một số tổ hợp đặc trưng ít gặp sẽ không đủ mẫu để mô hình ước lượng trọng số thật chuẩn.
* **Hơi bám theo tập train hơn một chút:** `Train Accuracy` ở `6:4` là `0,7316` (cao nhất trong 3 cách chia) nhưng `Test Accuracy` lại thấp nhất (`0,7299`), cho thấy mô hình hơi khớp vào nhiễu cục bộ của tập train khi dữ liệu ít.
* **Tập test lớn (`6.390` mẫu):** Tập kiểm tra chiếm tới $40\%$ dữ liệu nên chứa nhiều trường hợp nằm sát ranh giới giữa các mức lương hơn.

*(Dù vậy, chênh lệch giữa kịch bản tốt nhất `8:2` và thấp nhất `6:4` chỉ là **$0,50\%$**, chứng tỏ mô hình chạy rất ổn định chứ không bị trồi sụt thất thường theo cách chia tập.)*

---

## 4. Nhận xét thêm về hành vi của Softmax trên dữ liệu này

Nếu nhìn kỹ vào từng lớp qua ma trận nhầm lẫn, cả 3 tỷ lệ chia đều có chung một đặc điểm:
* **Hai nhóm hai đầu (`Lớp 0 – Thấp` và `Lớp 2 – Cao`) phân loại khá tốt** (F1 quanh mức `0,784 – 0,788`), vì sự khác biệt về năm kinh nghiệm, chức danh và khu vực địa lý giữa người mới đi làm với người thu nhập cao rất rõ ràng.
* **Nhóm ở giữa (`Lớp 1 – Trung bình`) dễ bị nhầm nhất** (F1 chỉ khoảng `0,618 – 0,628`). Ví dụ ở tỷ lệ `8:2`, trong `1.064` người thuộc nhóm Trung bình, mô hình đoán đúng `660` người nhưng nhầm `211` người sang nhóm Thấp và `193` người sang nhóm Cao. Điều này hoàn toàn bình thường vì vốn dĩ lương là biến liên tục được cắt thành 3 khoảng; những người có mức lương nằm sát hai vạch ranh giới rất khó tách bạch hoàn toàn chỉ bằng mặt phẳng tuyến tính của Softmax.

---

## 5. Kết luận chọn phương án

* Nếu ưu tiên **độ chính xác cao nhất**, nên chọn **tỷ lệ `8:2`** (`73,49%`).
* Nếu cần **cân bằng giữa lượng dữ liệu học và độ tin cậy khi kiểm thử**, **tỷ lệ `7:3`** (`73,02%` với gần `4.800` mẫu test) cũng là một lựa chọn rất hợp lý.
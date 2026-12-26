# Báo cáo Thực nghiệm: Mô hình Phân lớp Gaussian Naive Bayes

## 1. Cơ sở lý thuyết & Lý do lựa chọn mô hình

### 1.1. Nguyên lý hoạt động & Công thức cốt lõi
Bài toán đặt ra là phân loại mức thu nhập hằng năm của lập trình viên vào $C = 3$ phân lớp $k \in \{0, 1, 2\}$ (tương ứng **Thấp**, **Trung bình**, **Cao**) dựa trên vector đặc trưng đầu vào $\mathbf{x} = (x_1, x_2, \dots, x_d) \in \mathbb{R}^d$.

Theo **Định lý Bayes**, xác suất hậu nghiệm để mẫu $\mathbf{x}$ thuộc phân lớp $k$ là:
$$p(k \mid \mathbf{x}) = \frac{p(\mathbf{x} \mid k)\, p(k)}{p(\mathbf{x})}$$

Với **giả định ngây thơ (Naive Assumption)** rằng các đặc trưng $x_1, x_2, \dots, x_d$ độc lập có điều kiện theo xác suất khi đã biết nhãn phân lớp $k$, hàm khả dĩ được phân rã thành tích các xác suất thành phần:
$$p(\mathbf{x} \mid k) = \prod_{i=1}^{d} p(x_i \mid k)$$

Trong biến thể **Gaussian Naive Bayes (`GaussianNB`)**, mỗi đặc trưng liên tục $x_i$ trong lớp $k$ được giả định tuân theo phân phối chuẩn $x_i \sim \mathcal{N}(\mu_{ki}, \sigma_{ki}^2)$ với hàm mật độ xác suất:
$$p(x_i \mid k) = \frac{1}{\sqrt{2\pi\sigma_{ki}^2}} \exp\left( -\frac{(x_i - \mu_{ki})^2}{2\sigma_{ki}^2} \right)$$

Bộ tham số $\theta = \{\mu_{ki}, \sigma_{ki}^2\}$ được ước lượng trực tiếp từ tập huấn luyện bằng phương pháp **Hợp lý cực đại (MLE)**:
$$\mu_{ki} = \frac{1}{N_k} \sum_{\mathbf{x}^{(m)} \in \text{class } k} x_i^{(m)}, \qquad \sigma_{ki}^2 = \frac{1}{N_k} \sum_{\mathbf{x}^{(m)} \in \text{class } k} \left(x_i^{(m)} - \mu_{ki}\right)^2$$

Quy tắc dự đoán nhãn đầu ra (MAP — Maximum A Posteriori) sử dụng logarit tự nhiên để chuyển phép nhân thành phép cộng, tránh hiện tượng tràn số dưới (underflow):
$$\hat{y} = \arg\max_{k \in \{0, 1, 2\}} \left[ \ln p(k) + \sum_{i=1}^{d} \ln p(x_i \mid k) \right]$$

### 1.2. Lý do lựa chọn Naive Bayes và biến thể `GaussianNB`
1. **Vai trò làm mô hình cơ sở (Baseline):** Naive Bayes đại diện cho nhóm **mô hình sinh (Generative)**, tính toán trực tiếp từ phân phối xác suất mà không cần vòng lặp tối ưu hóa phức tạp. Tốc độ huấn luyện cực nhanh giúp thiết lập mốc tham chiếu chuẩn để đối chiếu với các mô hình phân biệt (như Softmax Regression).
2. **Tại sao bắt buộc chọn `GaussianNB` thay vì `MultinomialNB` hay `BernoulliNB`?**
   * `BernoulliNB` chỉ xử lý đặc trưng nhị phân rời rạc $x_i \in \{0, 1\}$.
   * `MultinomialNB` yêu cầu dữ liệu đầu vào là tần suất đếm không âm ($x_i \ge 0$).
   * Trong quy trình của nhóm, sau bước chuẩn hóa `StandardScaler` và giảm chiều `PCA` / `LDA`, toàn bộ đặc trưng đều chuyển thành **số thực liên tục ($x_i \in \mathbb{R}$) chứa cả giá trị âm và dương**. Vì vậy, `GaussianNB` là biến thể duy nhất phù hợp và đảm bảo tính nhất quán trên cả 3 không gian dữ liệu thử nghiệm.

---

## 2. Kết quả thực nghiệm

### 2.1. Tổng hợp hiệu năng qua 3 tỷ lệ chia & 3 không gian dữ liệu
Mô hình `GaussianNB` (tham số mặc định `priors=None`, `var_smoothing=1e-9`) được đánh giá đồng thời trên cả tập **Train** và **Test** qua 9 kịch bản (3 tỷ lệ chia `60:40`, `70:30`, `80:20` $\times$ 3 không gian đặc trưng: Dữ liệu gốc chuẩn hóa 167 chiều, PCA 134 chiều giữ 95% phương sai, và LDA 2 chiều):

| Tỷ lệ Train:Test | Không gian đặc trưng (Số chiều) | Train Accuracy | Test Accuracy | Gap Accuracy (Train - Test) | Train Macro F1 | Test Macro F1 | Gap Macro F1 (Train - Test) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **60 : 40** | Gốc chuẩn hóa (`scaled`, 167) | 62.87% | 62.32% | +0.56% | 59.56% | 58.83% | +0.73% |
| **60 : 40** | Giảm chiều PCA (`pca`, 134) | 54.85% | 53.27% | +1.58% | 53.97% | 52.31% | +1.66% |
| **60 : 40** | **Giảm chiều LDA (`lda`, 2)** | **71.57%** | **71.71%** | **-0.13%** | **71.69%** | **71.78%** | **-0.08%** |
| **70 : 30** | Gốc chuẩn hóa (`scaled`, 167) | 62.79% | 62.35% | +0.43% | 59.44% | 58.75% | +0.69% |
| **70 : 30** | Giảm chiều PCA (`pca`, 134) | 53.98% | 52.15% | +1.84% | 53.07% | 51.29% | +1.78% |
| **70 : 30** | **Giảm chiều LDA (`lda`, 2)** | **71.33%** | **71.68%** | **-0.36%** | **71.47%** | **71.82%** | **-0.34%** |
| **80 : 20** | Gốc chuẩn hóa (`scaled`, 167) | 63.05% | 61.63% | +1.42% | 59.65% | 57.82% | +1.83% |
| **80 : 20** | Giảm chiều PCA (`pca`, 134) | 53.95% | 51.99% | +1.96% | 52.68% | 50.55% | +2.13% |
| **80 : 20** | **Giảm chiều LDA (`lda`, 2)** | **71.29%** | **71.27%** | **+0.02%** | **71.42%** | **71.37%** | **+0.05%** |

**Nhận xét tổng quát:**
* **Không xảy ra hiện tượng Overfitting:** Chênh lệch độ chính xác giữa tập Train và tập Test (`Gap Accuracy`) ở toàn bộ 9 kịch bản đều rất nhỏ ($< 2\%$, riêng trên không gian LDA gần như bằng $0\%$). Điều này chứng tỏ quy trình chống rò rỉ dữ liệu của nhóm hoạt động chuẩn xác và mô hình có khả năng tổng quát hóa ổn định.
* **Hiệu quả vượt trội về cả độ chính xác lẫn tốc độ khi dùng LDA:** Nén dữ liệu từ 167 chiều xuống còn 2 chiều qua LDA giúp Test Accuracy tăng vọt lên **~71.7%** (tăng **+9.4%** so với dữ liệu gốc và **+18.4%** so với PCA), đồng thời rút ngắn thời gian huấn luyện xuống chỉ còn **0.0018 giây** (nhanh gấp $\sim 215$ lần so với 0.3945 giây trên dữ liệu gốc).

---

### 2.2. Chi tiết theo từng phân lớp & Phân tích Ma trận nhầm lẫn (Tỷ lệ 60:40)

Bảng đối chiếu chi tiết các thang đo Precision, Recall, F1-score trên tập Test (6.390 mẫu) ở tỷ lệ chia `60:40`:

| Không gian dữ liệu | Phân lớp | Precision | Recall | F1-score | Support |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **Giảm chiều LDA (2 chiều)** | Thấp (0) | 76.76% | 78.56% | **77.65%** | 2.132 |
| | Trung bình (1) | 60.21% | 62.05% | **61.11%** | 2.129 |
| | Cao (2) | 78.75% | 74.50% | **76.56%** | 2.129 |
| **Dữ liệu gốc chuẩn hóa (167 chiều)** | Thấp (0) | 70.72% | 76.45% | 73.47% | 2.132 |
| | Trung bình (1) | 58.18% | 24.05% | 34.03% | 2.129 |
| | Cao (2) | 57.41% | 86.43% | 68.99% | 2.129 |
| **Giảm chiều PCA (134 chiều)** | Thấp (0) | 67.34% | 48.26% | 56.23% | 2.132 |
| | Trung bình (1) | 53.02% | 35.46% | 42.50% | 2.129 |
| | Cao (2) | 47.12% | 76.09% | 58.20% | 2.129 |

**Phân tích Ma trận nhầm lẫn trên kịch bản tốt nhất (`GaussianNB | 60:40 | LDA`):**
* **Nhận diện xuất sắc hai nhóm cực trị:** Lớp **Thấp** dự đoán đúng **1.675 / 2.132** mẫu (Recall = 78.56%, F1 = 77.65%) và lớp **Cao** dự đoán đúng **1.586 / 2.129** mẫu (Recall = 74.50%, F1 = 76.56%). Tỷ lệ nhầm lẫn chéo giữa hai thái cực này rất thấp (chỉ **42** ca *Thấp* bị đoán nhầm thành *Cao* và **85** ca *Cao* bị đoán nhầm thành *Thấp*).
* **Điểm nghẽn tập trung ở vùng giao thoa Trung bình:** Lớp **Trung bình** dự đoán đúng **1.321 / 2.129** mẫu (F1 = 61.11%). Phần lớn sai số của toàn mô hình rơi vào nhóm này: có **422** ca *Trung bình* bị kéo sang *Thấp* và **386** ca bị đẩy sang *Cao* (đồng thời **415** ca *Thấp* và **458** ca *Cao* bị hút ngược về *Trung bình*).

---

## 3. Biện luận độ phù hợp giữa Dữ liệu & Mô hình

1. **Tại sao kết quả trên Dữ liệu gốc (167 chiều) và PCA (134 chiều) bị hạn chế?**
   * **Vi phạm giả định độc lập có điều kiện:** Tập khảo sát Stack Overflow chứa nhiều nhóm biến có tương quan chặt chẽ với nhau (như `WorkExp` tỷ lệ thuận với `YearsCode`, hoặc các hệ sinh thái công nghệ luôn đi kèm nhau). Sự trùng lặp thông tin này làm sai lệch tích xác suất $\prod_{i=1}^d p(x_i \mid k)$, khiến mô hình trên dữ liệu gốc bị thiên lệch mạnh về hai biên và làm Recall lớp **Trung bình** tụt xuống chỉ còn **24.05%**.
   * **Sai lệch phân phối chuẩn (Non-Gaussian):** Phần lớn các cột gốc là biến nhị phân thưa (One-Hot/Multi-Hot chỉ có hai đỉnh giá trị sau chuẩn hóa) chứ không tuân theo phân phối hình chuông trơn tru như giả thiết của `GaussianNB`.
   * **Hạn chế của PCA không giám sát:** PCA chỉ giữ lại các hướng có phương sai lớn nhất mà không quan tâm đến nhãn lương, làm mờ ranh giới phân tách giữa 3 nhóm thu nhập nên Test Accuracy giảm xuống mức ~52–53%.

2. **Tại sao `GaussianNB` cải thiện vượt bậc trên không gian LDA (2 chiều)?**
   * Phép chiếu LDA tối đa hóa tỷ số phương sai giữa các lớp trên phương sai nội lớp, giúp **khử tương quan** giữa hai trục đặc trưng mới ($LD_1, LD_2$) và gom cụm các mẫu cùng nhóm lương về dạng phân phối elip đối xứng quanh tâm lớp — khớp hoàn toàn với giả định phân phối chuẩn của `GaussianNB`. Nhờ đó, khả năng nhận diện lớp **Trung bình** được khôi phục cân bằng (F1 tăng từ **34.03%** lên **61.11%**).

3. **Kết luận về mức độ phù hợp của dữ liệu:**
   * Dữ liệu thô nhiều chiều chưa qua giảm chiều **không phù hợp** để áp dụng trực tiếp `GaussianNB`; mô hình chỉ phát huy hiệu quả tối đa khi kết hợp tiền xử lý **gom nhóm đặc trưng + giảm chiều tuyến tính có giám sát (LDA)**.
   * Ngưỡng trần độ chính xác ~71.7% phản ánh đúng giới hạn tự nhiên của dữ liệu khảo sát thực tế: hai lập trình viên có cùng hồ sơ kỹ năng và số năm kinh nghiệm vẫn có thể nhận mức lương chênh lệch quanh vùng trung bình do các yếu tố ẩn không nằm trong bảng hỏi (quy mô doanh nghiệp, năng lực đàm phán, tính chất dự án).
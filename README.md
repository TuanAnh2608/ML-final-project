**Cập nhật cho bài giữa kỳ**
# Mục tiêu

- Bài toán chính là bài toán phân loại, các phương pháp dự kiến dùng: NB, logistic/softmax, svm.
- Phân loại lương của Dev mức: thấp / tb / cao.

# Thông tin thành viên

| Tên TV                      | MSV      | Phân công                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| --------------------------- | -------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Phạm Tuấn Anh (Trưởng nhóm) | 24001972 | - GĐ 1: Lọc dữ liệu: Review đề xuất xóa các cột không cần thiết, quyết định các cột cần xóa. <br> - GĐ 2: Lọc dữ liệu lần 2: Xử lý các giá trị tất cả các cột (24 cột): Lọc Na, gom nhóm các giá trị, thực hiện việc mã hóa tất cả cột, chia train test, xử lý Na sau chia train test, chuẩn hóa dữ liệu. <br> - GĐ 3: Giảm chiều dữ liệu (2pp); làm slide phần: lọc dữ liệu, giảm chiều, GaussianNB, kết luận; review báo cáo, đề xuất & sửa đổi nd báo cáo trước khi nộp. |
| Phan Vũ Tuấn Anh            | 24001971 | - GĐ 1: Lọc dữ liệu: Giải thích ý nghĩa các cột và đề xuất xóa những cột không cần thiết từ cột 2-86. <br> - GĐ 2: Đề xuất xử lý các giá trị các cột từ cột 13 đến hết (na, ngoại lai...), thực hiện việc mã hóa các cột (brute force multi/one-hot các cột). <br> - GĐ 3: Thực hiện huấn luyện mô hình GaussianNB                                                                                                                                                          |
| Trịnh Minh Hiếu             | 24002010 | - GĐ 1: Lọc dữ liệu: Giải thích ý nghĩa các cột và đề xuất xóa những cột không cần thiết từ cột 87-172. <br> - GĐ 2: Lọc dữ liệu: Tương tự như Tuấn Anh 2 nhưng làm từ cột 1 đến 12..<br> - GĐ 3: Thực hiện huấn luyện mô hình Softmax, làm slide phần intro, softmax, làm báo cáo.                                                                                                                                                                                         |

> Nhiệm vụ GĐ 2 của nhóm trưởng đang trùng với 2 người còn lại do nộp muộn.

# Hướng dẫn tải tập data gốc.

- Link data gốc: [Click here](https://github.com/StackExchange/Survey/tree/main/packages/archive/2025)
- Cách tải nhanh:

```
git clone --filter=blob:none --no-checkout https://github.com/StackExchange/Survey.git
cd Survey
git sparse-checkout set packages/archive/2025
git checkout main
```

- Trong đó:
  - Tập dữ liệu gốc nằm tại: package/archive/2025/results.csv
  - File bổ sung giải thích các trường trong tập dữ liệu gốc tại: package/archive/2025/schema.csv
  - File giới thiệu: package/archive/2025/survey.pdf

- Tuy nhiên, file giải thích khá khó đọc. Bọn em đã thực hiện việc dịch và giải thích các trường chi tiết hơn tại thư mục /docs tại root của dự án.
  - docs/column_description_02_86.md: Giải thích các cột từ 2 đến 86. Cột 1 là cột id.
  - docs/column_description_87_172.md: Từ cột 87 đến 172.

# Cấu trúc dự án

> Do cấu trúc dự án được sắp xếp lộn xộn. Thầy chỉ cần để ý các đường dẫn nhóm đã liệt kê dưới đây.

**Tại root của dự án**

- src/: chứa code của cả nhóm.
  - src/code/share: Chứa các file lọc dữ liệu, được đánh thứ tự từ 1 đến 7, file giảm chiều 8, phân loại softmax.
  - File phân loại gaussianNB tại: src/code/PVTA/naive_bayes/run_gaussian_nb.py

- Tệp dữ liệu sau khi đã xử lý:
  - src/datasets/filtered_data.csv: Sau khi xóa cột, xử lý Na (trước chia train test), xử lý tuổi.
  - src/datasets/processed_data.csv: File cuối trước khi chia train/test, đã one-hot, multi-hot, ordinal một số cột.
  - Các thư mục 8020, 6040, 7030 chứa các tập dữ liệu đã được chia phục vụ cho việc huấn luyện mô hình.
    - VD trong thư mục 8020: X_train80.csv là file dữ liệu gốc đã xử lý, 80% cho train.

> Nếu thầy muốn chạy các file code. Chú ý đường dẫn trong file.

# Các kịch bản thực nghiệm

- 9 kịch bản:
  - 3 TH chia dữ liệu tỷ lệ: 80/20, 70/30, 60/40
  - 3 lần huấn luyện cho mỗi tỷ lệ: Huấn luyện trên dữ liệu gốc đã scale, trên tập đã giảm chiều bằng pca và giảm bằng lda.

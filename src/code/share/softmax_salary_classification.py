"""
================================================================================
MÔ HÌNH SOFTMAX REGRESSION - PHÂN LOẠI BẬC LƯƠNG (SALARY_CLASS)
================================================================================
Nhiệm vụ (Phân công lần 3 - Thành viên: TH):
    - Sử dụng thuật toán Softmax Regression (Multinomial Logistic Regression)
      để phân loại 3 mức thu nhập của lập trình viên:
        * Lớp 0: Thấp (Thap)
        * Lớp 1: Trung bình (Trung binh)
        * Lớp 2: Cao (Cao)
    - Thực nghiệm và đánh giá kết quả trên đúng 3 trường hợp chia tập train/test:
        1) Tỷ lệ 6:4 (Train 60% - Test 40%)
        2) Tỷ lệ 7:3 (Train 70% - Test 30%)
        3) Tỷ lệ 8:2 (Train 80% - Test 20%)

Cấu trúc dữ liệu đầu vào:
    - src/datasets/6040/{X_train60.csv, X_test40.csv, y_train60.csv, y_test40.csv}
    - src/datasets/7030/{X_train70.csv, X_test30.csv, y_train70.csv, y_test30.csv}
    - src/datasets/8020/{X_train80.csv, X_test20.csv, y_train80.csv, y_test20.csv}

Đầu ra tự động lưu vào thư mục outputs/:
    - outputs/softmax_results.csv          : Bảng tổng hợp các chỉ số đánh giá
    - outputs/softmax_detailed_reports.json: Chi tiết Confusion Matrix & Report

Cách chạy từ thư mục gốc dự án:
    python src/code/softmax_salary_classification.py
================================================================================
"""

from pathlib import Path
import json
import sys

import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


# ------------------------------------------------------------------------------
# 1. CẤU HÌNH ĐƯỜNG DẪN VÀ CÁC HẰNG SỐ CHUNG
# ------------------------------------------------------------------------------
# Tự động xác định thư mục gốc dự án (hỗ trợ cả khi đặt file ở src/code/ hoặc thư mục gốc)
_CURRENT_FILE = Path(__file__).resolve()
if (_CURRENT_FILE.parent / "src" / "datasets").is_dir():
    PROJECT_DIR = _CURRENT_FILE.parent
elif len(_CURRENT_FILE.parents) >= 3 and (_CURRENT_FILE.parents[2] / "src" / "datasets").is_dir():
    PROJECT_DIR = _CURRENT_FILE.parents[2]
else:
    PROJECT_DIR = Path.cwd()

DATA_DIR = PROJECT_DIR / "src" / "datasets"
OUTPUT_DIR = PROJECT_DIR / "outputs"

# Định nghĩa 3 nhãn lớp mục tiêu của bài toán
CLASS_LABELS = [0, 1, 2]
CLASS_NAMES = ["Thap", "Trung binh", "Cao"]

# Danh sách 3 kịch bản chia dữ liệu train/test theo phân công (6:4, 7:3, 8:2)
STANDARD_SPLITS = [
    ("6:4", "6040", "X_train60.csv", "X_test40.csv", "y_train60.csv", "y_test40.csv"),
    ("7:3", "7030", "X_train70.csv", "X_test30.csv", "y_train70.csv", "y_test30.csv"),
    ("8:2", "8020", "X_train80.csv", "X_test20.csv", "y_train80.csv", "y_test20.csv"),
]


# ------------------------------------------------------------------------------
# 2. HÀM ĐỌC VÀ KIỂM TRA TÍNH HỢP LỆ CỦA DỮ LIỆU
# ------------------------------------------------------------------------------
def read_dataset(
    folder: Path,
    x_train_file: str,
    x_test_file: str,
    y_train_file: str,
    y_test_file: str,
):
    """
    Đọc và kiểm tra toàn diện tính hợp lệ của một bộ dữ liệu train/test.

    Các bước kiểm tra bảo vệ:
        1. Đảm bảo tồn tại đủ 4 file CSV (X_train, X_test, y_train, y_test).
        2. Đảm bảo file nhãn y chỉ có đúng 1 cột duy nhất.
        3. Đảm bảo tên và thứ tự các cột đặc trưng giữa train và test khớp nhau.
        4. Đảm bảo dữ liệu không bị rỗng và không chứa giá trị thiếu (NaN).
        5. Đảm bảo giá trị nhãn nằm trong {0, 1, 2} và tập train có đủ cả 3 lớp.
        6. Đảm bảo toàn bộ cột đặc trưng là dữ liệu dạng số.
    """
    required_files = [x_train_file, x_test_file, y_train_file, y_test_file]
    missing = [name for name in required_files if not (folder / name).is_file()]
    if missing:
        raise FileNotFoundError(
            f"Thiếu file dữ liệu trong {folder}: {', '.join(missing)}"
        )

    # Đọc các file CSV từ ổ đĩa
    X_train = pd.read_csv(folder / x_train_file)
    X_test = pd.read_csv(folder / x_test_file)
    y_train_df = pd.read_csv(folder / y_train_file)
    y_test_df = pd.read_csv(folder / y_test_file)

    # Kiểm tra file nhãn y phải có đúng 1 cột
    if y_train_df.shape[1] != 1 or y_test_df.shape[1] != 1:
        raise ValueError("Mỗi file y_train/y_test phải chỉ chứa đúng 1 cột nhãn.")

    # Chuyển cột nhãn từ DataFrame 1 cột thành Series 1 chiều
    y_train = y_train_df.iloc[:, 0]
    y_test = y_test_df.iloc[:, 0]

    # Kiểm tra tính đồng nhất về tên và thứ tự cột giữa tập train và test
    if list(X_train.columns) != list(X_test.columns):
        raise ValueError(
            f"Tên hoặc thứ tự cột train/test không khớp trong thư mục {folder.name}."
        )

    # Kiểm tra tập dữ liệu không được rỗng
    if X_train.empty or X_test.empty:
        raise ValueError(f"Tập train hoặc test bị rỗng trong thư mục {folder.name}.")

    # Kiểm tra dữ liệu đã được làm sạch hoàn toàn, không còn NaN
    if X_train.isna().any().any() or X_test.isna().any().any():
        raise ValueError(f"Phát hiện giá trị NaN trong X của thư mục {folder.name}.")
    if y_train.isna().any() or y_test.isna().any():
        raise ValueError(f"Phát hiện giá trị NaN trong y của thư mục {folder.name}.")

    # Kiểm tra tính hợp lệ của các nhãn lớp
    if not set(pd.unique(y_train)).issubset(set(CLASS_LABELS)):
        raise ValueError(f"Nhãn tập train không nằm trong tập hợp lệ {CLASS_LABELS}.")
    if not set(pd.unique(y_test)).issubset(set(CLASS_LABELS)):
        raise ValueError(f"Nhãn tập test không nằm trong tập hợp lệ {CLASS_LABELS}.")

    missing_train_classes = sorted(set(CLASS_LABELS) - set(pd.unique(y_train)))
    if missing_train_classes:
        raise ValueError(
            f"Tập train {folder.name} thiếu lớp {missing_train_classes}; "
            "mô hình Softmax không thể học lớp không xuất hiện trong tập huấn luyện."
        )

    # Ép kiểu toàn bộ đặc trưng sang dạng số để đưa vào mô hình
    try:
        X_train = X_train.apply(pd.to_numeric, errors="raise")
        X_test = X_test.apply(pd.to_numeric, errors="raise")
    except (ValueError, TypeError) as exc:
        raise ValueError(
            f"Có cột đặc trưng không phải dạng số trong thư mục {folder.name}."
        ) from exc

    return X_train, y_train, X_test, y_test


# ------------------------------------------------------------------------------
# 3. XÂY DỰNG PIPELINE MÔ HÌNH SOFTMAX REGRESSION
# ------------------------------------------------------------------------------
def build_softmax_pipeline():
    """
    Khởi tạo Pipeline kết hợp chuẩn hóa đặc trưng và mô hình Softmax Regression.

    Lý do dùng Pipeline:
        - StandardScaler chỉ tính trung bình (mean) và độ lệch chuẩn (std) trên
          tập train khi gọi .fit(), sau đó dùng chính tham số đó để chuẩn hóa tập
          test khi gọi .predict().
        - Ngăn chặn tuyệt đối hiện tượng rò rỉ dữ liệu (Data Leakage).
    """
    return make_pipeline(
        # Bước 1: Chuẩn hóa dữ liệu về phân phối có mean = 0, std = 1
        # Đưa các biến số đếm/thứ tự (*_count, YearsCode, WorkExp...) và biến
        # nhị phân (0/1) về cùng thang đo để mô hình hội tụ nhanh và ổn định.
        StandardScaler(),

        # Bước 2: Huấn luyện mô hình Softmax Regression
        # - Với bài toán 3 lớp (0, 1, 2), LogisticRegression tự động áp dụng
        #   hàm Softmax đa lớp và tối ưu hàm mất mát Cross-Entropy.
        # - solver="lbfgs": Thuật toán tối ưu chuẩn cho bài toán đa lớp.
        # - max_iter=1000: Đảm bảo đủ số vòng lặp tối đa để hội tụ trên 144 cột.
        # - random_state=42: Cố định hạt giống ngẫu nhiên để tái lập kết quả.
        LogisticRegression(
            solver="lbfgs",
            max_iter=1000,
            random_state=42,
        ),
    )


# ------------------------------------------------------------------------------
# 4. HUẤN LUYỆN VÀ ĐÁNH GIÁ TRÊN TỪNG TỶ LỆ CHIA TẬP
# ------------------------------------------------------------------------------
def evaluate_split(split_name: str, X_train, y_train, X_test, y_test):
    """
    Huấn luyện mô hình Softmax trên tập train và đánh giá chi tiết trên tập test.

    Trả về:
        - metrics (dict): Các chỉ số tóm tắt (Accuracy, Macro F1, F1 từng lớp).
        - cm (ndarray): Ma trận nhầm lẫn 3x3 trên tập test.
        - report_text (str): Báo cáo phân loại dạng văn bản có gắn nhãn rõ ràng.
        - report_dict (dict): Báo cáo phân loại dạng từ điển để lưu file JSON.
    """
    # 1. Khởi tạo pipeline và huấn luyện mô hình trên tập train
    model = build_softmax_pipeline()
    model.fit(X_train, y_train)

    # 2. Dự đoán nhãn trên cả tập train (kiểm tra overfitting) và tập test (đánh giá)
    y_train_pred = model.predict(X_train)
    y_test_pred = model.predict(X_test)

    # 3. Tính các độ đo đánh giá hiệu năng
    train_acc = accuracy_score(y_train, y_train_pred)
    test_acc = accuracy_score(y_test, y_test_pred)
    macro_f1 = f1_score(
        y_test,
        y_test_pred,
        labels=CLASS_LABELS,
        average="macro",
        zero_division=0,
    )
    per_class_f1 = f1_score(
        y_test,
        y_test_pred,
        labels=CLASS_LABELS,
        average=None,
        zero_division=0,
    )

    # 4. Tạo ma trận nhầm lẫn và báo cáo phân loại chi tiết từng lớp
    cm = confusion_matrix(y_test, y_test_pred, labels=CLASS_LABELS)
    report_text = classification_report(
        y_test,
        y_test_pred,
        labels=CLASS_LABELS,
        target_names=CLASS_NAMES,
        digits=4,
        zero_division=0,
    )
    report_dict = classification_report(
        y_test,
        y_test_pred,
        labels=CLASS_LABELS,
        target_names=CLASS_NAMES,
        output_dict=True,
        zero_division=0,
    )

    # 5. In kết quả đánh giá ra màn hình console
    print("\n" + "=" * 72)
    print(f"KỊCH BẢN CHIA TẬP: {split_name}")
    print(
        f"Kích thước: Train = {len(X_train)} mẫu | Test = {len(X_test)} mẫu "
        f"| Số đặc trưng = {X_train.shape[1]}"
    )
    print(f"Train Accuracy : {train_acc:.4f}")
    print(f"Test Accuracy  : {test_acc:.4f}")
    print(f"Test Macro F1  : {macro_f1:.4f}")
    print("\nMa trận nhầm lẫn (Confusion Matrix - hàng: thực tế, cột: dự đoán):")
    print(
        pd.DataFrame(
            cm,
            index=[f"Thuc_te_{name}" for name in CLASS_NAMES],
            columns=[f"Du_doan_{name}" for name in CLASS_NAMES],
        ).to_string()
    )
    print("\nBáo cáo phân loại chi tiết từng lớp:")
    print(report_text)

    metrics = {
        "Kich_ban": split_name,
        "Train_Mau": len(X_train),
        "Test_Mau": len(X_test),
        "So_dac_trung": X_train.shape[1],
        "Train_Accuracy": round(train_acc, 4),
        "Test_Accuracy": round(test_acc, 4),
        "Macro_F1": round(macro_f1, 4),
        "F1_Thap": round(per_class_f1[0], 4),
        "F1_Trung_binh": round(per_class_f1[1], 4),
        "F1_Cao": round(per_class_f1[2], 4),
    }

    return metrics, cm, report_text, report_dict


# ------------------------------------------------------------------------------
# 5. LUỒNG THỰC THI CHÍNH
# ------------------------------------------------------------------------------
def main():
    # Tạo thư mục outputs/ nếu chưa tồn tại
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    summary_results = []
    detail_reports = {}

    # Chạy và đánh giá trên đúng 3 trường hợp chia tập: 6:4, 7:3 và 8:2
    for split_name, sub_dir, xtr, xte, ytr, yte in STANDARD_SPLITS:
        folder = DATA_DIR / sub_dir
        X_train, y_train, X_test, y_test = read_dataset(
            folder, xtr, xte, ytr, yte
        )
        metrics, cm, report_text, report_dict = evaluate_split(
            split_name, X_train, y_train, X_test, y_test
        )
        summary_results.append(metrics)
        detail_reports[split_name] = {
            "confusion_matrix": cm.tolist(),
            "classification_report": report_dict,
            "classification_report_text": report_text,
        }

    # Xuất bảng tổng hợp CSV và báo cáo chi tiết JSON ra thư mục outputs/
    summary_df = pd.DataFrame(summary_results)
    summary_path = OUTPUT_DIR / "softmax_results.csv"
    summary_df.to_csv(summary_path, index=False, encoding="utf-8-sig")

    report_path = OUTPUT_DIR / "softmax_detailed_reports.json"
    with report_path.open("w", encoding="utf-8") as file:
        json.dump(detail_reports, file, ensure_ascii=False, indent=2)

    print("\n" + "=" * 72)
    print("BẢNG TỔNG HỢP KẾT QUẢ MÔ HÌNH SOFTMAX REGRESSION")
    print("=" * 72)
    print(summary_df.to_string(index=False))

if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"\nLỖI THỰC THI: {error}", file=sys.stderr)
        sys.exit(1)

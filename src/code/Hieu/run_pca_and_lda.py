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

_CURRENT_FILE = Path(__file__).resolve()
if (_CURRENT_FILE.parent / "src" / "datasets").is_dir():
    PROJECT_DIR = _CURRENT_FILE.parent
elif len(_CURRENT_FILE.parents) >= 3 and (_CURRENT_FILE.parents[2] / "src" / "datasets").is_dir():
    PROJECT_DIR = _CURRENT_FILE.parents[2]
else:
    PROJECT_DIR = Path.cwd()

DATA_DIR = PROJECT_DIR / "src" / "datasets"
OUTPUT_DIR = PROJECT_DIR / "outputs"

CLASS_LABELS = [0, 1, 2]
CLASS_NAMES = ["Thap", "Trung binh", "Cao"]

# Cấu hình chạy cả PCA và LDA trên 3 tỷ lệ 6:4, 7:3, 8:2
REDUCED_SPLITS = [
    ("6:4_PCA", "PCA", "6040", "X_train60_pca.csv", "X_test40_pca.csv", "y_train60.csv", "y_test40.csv"),
    ("7:3_PCA", "PCA", "7030", "X_train70_pca.csv", "X_test30_pca.csv", "y_train70.csv", "y_test30.csv"),
    ("8:2_PCA", "PCA", "8020", "X_train80_pca.csv", "X_test20_pca.csv", "y_train80.csv", "y_test20.csv"),
    ("6:4_LDA", "LDA", "6040", "X_train60_lda.csv", "X_test40_lda.csv", "y_train60.csv", "y_test40.csv"),
    ("7:3_LDA", "LDA", "7030", "X_train70_lda.csv", "X_test30_lda.csv", "y_train70.csv", "y_test30.csv"),
    ("8:2_LDA", "LDA", "8020", "X_train80_lda.csv", "X_test20_lda.csv", "y_train80.csv", "y_test20.csv"),
]


def read_dataset(folder: Path, x_train_file: str, x_test_file: str, y_train_file: str, y_test_file: str):
    required_files = [x_train_file, x_test_file, y_train_file, y_test_file]
    missing = [name for name in required_files if not (folder / name).is_file()]
    if missing:
        raise FileNotFoundError(f"Thiếu file dữ liệu trong {folder}: {', '.join(missing)}")

    X_train = pd.read_csv(folder / x_train_file)
    X_test = pd.read_csv(folder / x_test_file)
    y_train_df = pd.read_csv(folder / y_train_file)
    y_test_df = pd.read_csv(folder / y_test_file)

    if y_train_df.shape[1] != 1 or y_test_df.shape[1] != 1:
        raise ValueError("Mỗi file y_train/y_test phải chỉ chứa đúng 1 cột nhãn.")

    y_train = y_train_df.iloc[:, 0]
    y_test = y_test_df.iloc[:, 0]

    if list(X_train.columns) != list(X_test.columns):
        raise ValueError(f"Tên hoặc thứ tự cột train/test không khớp trong {folder.name}.")
    if X_train.empty or X_test.empty:
        raise ValueError(f"Tập train hoặc test bị rỗng trong {folder.name}.")
    if X_train.isna().any().any() or X_test.isna().any().any():
        raise ValueError(f"Phát hiện giá trị NaN trong X của {folder.name}.")
    if y_train.isna().any() or y_test.isna().any():
        raise ValueError(f"Phát hiện giá trị NaN trong y của {folder.name}.")

    X_train = X_train.apply(pd.to_numeric, errors="raise")
    X_test = X_test.apply(pd.to_numeric, errors="raise")
    return X_train, y_train, X_test, y_test


def build_softmax_model():
    return LogisticRegression(solver="lbfgs", max_iter=1000, random_state=42)


def evaluate_split(split_name: str, method: str, X_train, y_train, X_test, y_test):
    model = build_softmax_model()
    model.fit(X_train, y_train)

    y_train_pred = model.predict(X_train)
    y_test_pred = model.predict(X_test)

    train_acc = accuracy_score(y_train, y_train_pred)
    test_acc = accuracy_score(y_test, y_test_pred)
    macro_f1 = f1_score(y_test, y_test_pred, labels=CLASS_LABELS, average="macro", zero_division=0)
    per_class_f1 = f1_score(y_test, y_test_pred, labels=CLASS_LABELS, average=None, zero_division=0)

    cm = confusion_matrix(y_test, y_test_pred, labels=CLASS_LABELS)
    report_text = classification_report(y_test, y_test_pred, labels=CLASS_LABELS, target_names=CLASS_NAMES, digits=4, zero_division=0)
    report_dict = classification_report(y_test, y_test_pred, labels=CLASS_LABELS, target_names=CLASS_NAMES, output_dict=True, zero_division=0)

    print("\n" + "=" * 72)
    print(f"[GIẢM CHIỀU - {method}] KỊCH BẢN: {split_name} | Số chiều = {X_train.shape[1]}")
    print(f"Train Accuracy : {train_acc:.4f} | Test Accuracy : {test_acc:.4f} | Gap : {train_acc - test_acc:+.4f}")
    print(f"Test Macro F1  : {macro_f1:.4f}")
    print(report_text)

    metrics = {
        "Kich_ban": split_name,
        "Phuong_phap": method,
        "Train_Mau": len(X_train),
        "Test_Mau": len(X_test),
        "So_dac_trung": X_train.shape[1],
        "Train_Accuracy": round(train_acc, 4),
        "Test_Accuracy": round(test_acc, 4),
        "Chenh_lech_Acc": round(train_acc - test_acc, 4),
        "Macro_F1": round(macro_f1, 4),
        "F1_Thap": round(per_class_f1[0], 4),
        "F1_Trung_binh": round(per_class_f1[1], 4),
        "F1_Cao": round(per_class_f1[2], 4),
    }
    return metrics, cm, report_text, report_dict


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    summary_results = []
    detail_reports = {}

    for split_name, method, sub_dir, xtr, xte, ytr, yte in REDUCED_SPLITS:
        folder = DATA_DIR / sub_dir
        X_train, y_train, X_test, y_test = read_dataset(folder, xtr, xte, ytr, yte)
        metrics, cm, report_text, report_dict = evaluate_split(split_name, method, X_train, y_train, X_test, y_test)
        summary_results.append(metrics)
        detail_reports[split_name] = {
            "phuong_phap": method,
            "confusion_matrix": cm.tolist(),
            "classification_report": report_dict,
            "classification_report_text": report_text,
        }

    summary_df = pd.DataFrame(summary_results)
    summary_df.to_csv(OUTPUT_DIR / "softmax_reduced_results.csv", index=False, encoding="utf-8-sig")
    with (OUTPUT_DIR / "softmax_reduced_reports.json").open("w", encoding="utf-8") as f:
        json.dump(detail_reports, f, ensure_ascii=False, indent=2)

    print("\n" + "=" * 72)
    print("TỔNG HỢP KẾT QUẢ SOFTMAX - BỘ DỮ LIỆU ĐÃ GIẢM CHIỀU (PCA & LDA)")
    print("=" * 72)
    print(summary_df.to_string(index=False))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"\nLỖI THỰC THI: {error}", file=sys.stderr)
        sys.exit(1)
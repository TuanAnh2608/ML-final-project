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

# 3 tỷ lệ chia tập trên bộ dữ liệu đã scale (chưa giảm chiều)
SCALED_SPLITS = [
    ("6:4", "6040", "X_train60_scaled.csv", "X_test40_scaled.csv", "y_train60.csv", "y_test40.csv"),
    ("7:3", "7030", "X_train70_scaled.csv", "X_test30_scaled.csv", "y_train70.csv", "y_test30.csv"),
    ("8:2", "8020", "X_train80_scaled.csv", "X_test20_scaled.csv", "y_train80.csv", "y_test20.csv"),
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
    if not set(pd.unique(y_train)).issubset(set(CLASS_LABELS)) or not set(pd.unique(y_test)).issubset(set(CLASS_LABELS)):
        raise ValueError(f"Nhãn không nằm trong tập hợp lệ {CLASS_LABELS}.")

    missing_train_classes = sorted(set(CLASS_LABELS) - set(pd.unique(y_train)))
    if missing_train_classes:
        raise ValueError(f"Tập train {folder.name} thiếu lớp {missing_train_classes}.")

    X_train = X_train.apply(pd.to_numeric, errors="raise")
    X_test = X_test.apply(pd.to_numeric, errors="raise")
    return X_train, y_train, X_test, y_test


def build_softmax_model():
    return LogisticRegression(solver="lbfgs", max_iter=1000, random_state=42)


def evaluate_split(split_name: str, X_train, y_train, X_test, y_test):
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
    print(f"[SCALED - CHƯA GIẢM CHIỀU] TỶ LỆ: {split_name} | Số đặc trưng = {X_train.shape[1]}")
    print(f"Train Accuracy : {train_acc:.4f} | Test Accuracy : {test_acc:.4f} | Gap : {train_acc - test_acc:+.4f}")
    print(f"Test Macro F1  : {macro_f1:.4f}")
    print(report_text)

    metrics = {
        "Kich_ban": f"{split_name}_scaled",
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

    for split_name, sub_dir, xtr, xte, ytr, yte in SCALED_SPLITS:
        folder = DATA_DIR / sub_dir
        X_train, y_train, X_test, y_test = read_dataset(folder, xtr, xte, ytr, yte)
        metrics, cm, report_text, report_dict = evaluate_split(split_name, X_train, y_train, X_test, y_test)
        summary_results.append(metrics)
        detail_reports[split_name] = {
            "confusion_matrix": cm.tolist(),
            "classification_report": report_dict,
            "classification_report_text": report_text,
        }

    summary_df = pd.DataFrame(summary_results)
    summary_df.to_csv(OUTPUT_DIR / "softmax_scaled_results.csv", index=False, encoding="utf-8-sig")
    with (OUTPUT_DIR / "softmax_scaled_reports.json").open("w", encoding="utf-8") as f:
        json.dump(detail_reports, f, ensure_ascii=False, indent=2)

    print("\n" + "=" * 72)
    print("TỔNG HỢP KẾT QUẢ SOFTMAX - BỘ DỮ LIỆU SCALED (CHƯA GIẢM CHIỀU)")
    print("=" * 72)
    print(summary_df.to_string(index=False))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"\nLỖI THỰC THI: {error}", file=sys.stderr)
        sys.exit(1)
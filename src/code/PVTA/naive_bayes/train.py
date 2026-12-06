from __future__ import annotations

import platform
import time
from datetime import datetime
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_recall_fscore_support,
)
from sklearn.naive_bayes import GaussianNB

PROJECT_ROOT = Path(__file__).resolve().parents[4]
DATASET_ROOT = PROJECT_ROOT / "src" / "datasets"
RESULTS_ROOT = PROJECT_ROOT / "src" / "results" / "PVTA" / "naive_bayes"
CLASS_LABELS = [0, 1, 2]
CLASS_NAMES = ["Thấp", "Trung bình", "Cao"]

EXPERIMENTS = [
    ("6040", 60, 40),
    ("7030", 70, 30),
    ("8020", 80, 20),
]

# 3 kịch bản không gian đặc trưng: Dữ liệu gốc (đã chuẩn hóa), PCA, LDA
FEATURE_VARIANTS = [
    ("scaled", "_scaled", "Dữ liệu gốc (đã chuẩn hóa StandardScaler)"),
    ("pca", "_pca", "Giảm chiều PCA"),
    ("lda", "_lda", "Giảm chiều LDA"),
]


def load_experiment(
    folder_name: str,
    train_percent: int,
    test_percent: int,
    file_suffix: str,
):
    folder = DATASET_ROOT / folder_name
    x_train_path = folder / f"X_train{train_percent}{file_suffix}.csv"
    x_test_path = folder / f"X_test{test_percent}{file_suffix}.csv"
    y_train_path = folder / f"y_train{train_percent}.csv"
    y_test_path = folder / f"y_test{test_percent}.csv"

    for p in (x_train_path, x_test_path, y_train_path, y_test_path):
        if not p.exists():
            raise FileNotFoundError(f"Không tìm thấy file dữ liệu: {p}")

    X_train = pd.read_csv(x_train_path)
    X_test = pd.read_csv(x_test_path)
    y_train_frame = pd.read_csv(y_train_path)
    y_test_frame = pd.read_csv(y_test_path)

    if list(y_train_frame.columns) != ["Salary_Class"]:
        raise ValueError(f"Nhãn train không đúng định dạng tại {folder}")
    if list(y_test_frame.columns) != ["Salary_Class"]:
        raise ValueError(f"Nhãn test không đúng định dạng tại {folder}")
    if len(X_train) != len(y_train_frame) or len(X_test) != len(y_test_frame):
        raise ValueError(f"Số dòng X và y không khớp tại {x_train_path.name}")
    if X_train.shape[1] != X_test.shape[1]:
        raise ValueError(f"Số đặc trưng train-test không khớp tại {x_train_path.name}")
    if not X_train.columns.equals(X_test.columns):
        raise ValueError(
            f"Tên hoặc thứ tự đặc trưng train-test không khớp tại {x_train_path.name}"
        )
    if not all(pd.api.types.is_numeric_dtype(dtype) for dtype in X_train.dtypes):
        raise TypeError(
            f"Có đặc trưng train không phải kiểu số tại {x_train_path.name}"
        )
    if not all(pd.api.types.is_numeric_dtype(dtype) for dtype in X_test.dtypes):
        raise TypeError(f"Có đặc trưng test không phải kiểu số tại {x_test_path.name}")
    if X_train.isna().any().any() or X_test.isna().any().any():
        raise ValueError(f"Có giá trị thiếu trong X tại {x_train_path.name}")
    if not np.isfinite(X_train.to_numpy(dtype=float)).all():
        raise ValueError(f"Có giá trị vô hạn trong X_train tại {x_train_path.name}")
    if not np.isfinite(X_test.to_numpy(dtype=float)).all():
        raise ValueError(f"Có giá trị vô hạn trong X_test tại {x_test_path.name}")

    y_train = y_train_frame["Salary_Class"]
    y_test = y_test_frame["Salary_Class"]
    if not set(y_train.unique()).issubset(CLASS_LABELS):
        raise ValueError(f"y_train chứa nhãn ngoài 0, 1, 2 tại {folder}")
    if not set(y_test.unique()).issubset(CLASS_LABELS):
        raise ValueError(f"y_test chứa nhãn ngoài 0, 1, 2 tại {folder}")
    if set(y_train.unique()) != set(CLASS_LABELS):
        raise ValueError(f"y_train không có đủ ba lớp tại {folder}")

    return X_train, X_test, y_train, y_test


def evaluate_split(y_true: pd.Series, y_pred: np.ndarray) -> dict:
    acc = accuracy_score(y_true, y_pred)
    precision_macro, recall_macro, f1_macro, _ = precision_recall_fscore_support(
        y_true, y_pred, labels=CLASS_LABELS, average="macro", zero_division=0
    )
    precision_weighted, recall_weighted, f1_weighted, _ = (
        precision_recall_fscore_support(
            y_true, y_pred, labels=CLASS_LABELS, average="weighted", zero_division=0
        )
    )
    report = classification_report(
        y_true,
        y_pred,
        labels=CLASS_LABELS,
        target_names=CLASS_NAMES,
        digits=4,
        zero_division=0,
    )
    matrix = confusion_matrix(y_true, y_pred, labels=CLASS_LABELS)

    return {
        "accuracy": acc,
        "precision_macro": precision_macro,
        "recall_macro": recall_macro,
        "f1_macro": f1_macro,
        "precision_weighted": precision_weighted,
        "recall_weighted": recall_weighted,
        "f1_weighted": f1_weighted,
        "report": report,
        "matrix": matrix,
    }


def run_experiment(
    folder_name: str,
    train_percent: int,
    test_percent: int,
    variant_key: str,
    file_suffix: str,
    variant_desc: str,
    results_dir: Path,
) -> dict:
    X_train, X_test, y_train, y_test = load_experiment(
        folder_name, train_percent, test_percent, file_suffix
    )

    model = GaussianNB()
    start = time.perf_counter()
    model.fit(X_train, y_train)
    train_seconds = time.perf_counter() - start

    # Dự đoán trên tập Train (để kiểm tra Overfit / Underfit)
    y_train_pred = model.predict(X_train)
    train_metrics = evaluate_split(y_train, y_train_pred)

    # Dự đoán trên tập Test
    start = time.perf_counter()
    y_test_pred = model.predict(X_test)
    predict_seconds = time.perf_counter() - start
    test_metrics = evaluate_split(y_test, y_test_pred)

    out_suffix = f"{train_percent}_{test_percent}_{variant_key}"

    # 1. Xuất báo cáo chi tiết cho cả Train và Test vào cùng file report
    report_text = (
        f"GaussianNB | Train {train_percent}% / Test {test_percent}% | Dữ liệu: {variant_desc}\n"
        f"Số dòng train: {len(X_train)}; số dòng test: {len(X_test)}; "
        f"số đặc trưng: {X_train.shape[1]}\n"
        f"Thời gian huấn luyện (giây): {train_seconds:.6f}\n"
        f"Thời gian dự đoán test (giây): {predict_seconds:.6f}\n"
        f"Train Accuracy: {train_metrics['accuracy']:.6f} | "
        f"Test Accuracy: {test_metrics['accuracy']:.6f} | "
        f"Chênh lệch (Train - Test): {train_metrics['accuracy'] - test_metrics['accuracy']:+.6f}\n"
        f"{'=' * 70}\n"
        f"[ĐÁNH GIÁ TRÊN TẬP TEST]\n"
        f"{test_metrics['report']}\n"
        f"{'=' * 70}\n"
        f"[ĐÁNH GIÁ TRÊN TẬP TRAIN - KIỂM TRA OVERFIT / UNDERFIT]\n"
        f"{train_metrics['report']}"
    )
    (results_dir / f"classification_report_{out_suffix}.txt").write_text(
        report_text, encoding="utf-8"
    )

    # 2. Xuất Confusion Matrix của tập Test (CSV + PNG)
    pd.DataFrame(
        test_metrics["matrix"],
        index=[f"Actual_{name}" for name in CLASS_NAMES],
        columns=[f"Predicted_{name}" for name in CLASS_NAMES],
    ).to_csv(
        results_dir / f"confusion_matrix_{out_suffix}_test.csv", index_label="actual"
    )

    # 3. Xuất Confusion Matrix của tập Train (CSV)
    pd.DataFrame(
        train_metrics["matrix"],
        index=[f"Actual_{name}" for name in CLASS_NAMES],
        columns=[f"Predicted_{name}" for name in CLASS_NAMES],
    ).to_csv(
        results_dir / f"confusion_matrix_{out_suffix}_train.csv", index_label="actual"
    )

    # Vẽ Confusion Matrix so sánh cạnh nhau: Trái = Train, Phải = Test
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.4))
    for ax, split_title, mat in [
        (
            axes[0],
            f"Train ({train_percent}%) | Acc={train_metrics['accuracy']:.3f}",
            train_metrics["matrix"],
        ),
        (
            axes[1],
            f"Test ({test_percent}%) | Acc={test_metrics['accuracy']:.3f}",
            test_metrics["matrix"],
        ),
    ]:
        disp = ConfusionMatrixDisplay(confusion_matrix=mat, display_labels=CLASS_NAMES)
        disp.plot(ax=ax, cmap="Blues", values_format="d", colorbar=False)
        ax.set_title(split_title, fontsize=10.5)
        ax.set_xlabel("Predicted class")
        ax.set_ylabel("Actual class")

    fig.suptitle(
        f"GaussianNB | {train_percent}%/{test_percent}% ({variant_key})",
        fontweight="bold",
    )
    fig.tight_layout()
    fig.savefig(results_dir / f"confusion_matrix_{out_suffix}.png", dpi=160)
    plt.close(fig)

    return {
        "train_test_ratio": f"{train_percent}:{test_percent}",
        "feature_set": variant_key,
        "train_rows": len(X_train),
        "test_rows": len(X_test),
        "n_features": X_train.shape[1],
        "train_accuracy": train_metrics["accuracy"],
        "test_accuracy": test_metrics["accuracy"],
        "gap_accuracy": train_metrics["accuracy"] - test_metrics["accuracy"],
        "train_f1_macro": train_metrics["f1_macro"],
        "test_f1_macro": test_metrics["f1_macro"],
        "gap_f1_macro": train_metrics["f1_macro"] - test_metrics["f1_macro"],
        "test_precision_macro": test_metrics["precision_macro"],
        "test_recall_macro": test_metrics["recall_macro"],
        "test_precision_weighted": test_metrics["precision_weighted"],
        "test_recall_weighted": test_metrics["recall_weighted"],
        "test_f1_weighted": test_metrics["f1_weighted"],
        "train_seconds": train_seconds,
        "predict_seconds": predict_seconds,
    }


def main() -> None:
    RESULTS_ROOT.mkdir(parents=True, exist_ok=True)
    run_dir = RESULTS_ROOT / datetime.now().strftime("run_%Y%m%d_%H%M%S_%f")
    run_dir.mkdir()

    results = [
        run_experiment(
            folder,
            train_percent,
            test_percent,
            variant_key,
            file_suffix,
            variant_desc,
            run_dir,
        )
        for folder, train_percent, test_percent in EXPERIMENTS
        for variant_key, file_suffix, variant_desc in FEATURE_VARIANTS
    ]

    summary = pd.DataFrame(results)
    summary.to_csv(run_dir / "metrics_summary.csv", index=False)

    # Xuất thêm bảng rút gọn chuyên biệt để đối chiếu Overfit/Underfit (Train vs Test)
    overfit_cols = [
        "train_test_ratio",
        "feature_set",
        "n_features",
        "train_accuracy",
        "test_accuracy",
        "gap_accuracy",
        "train_f1_macro",
        "test_f1_macro",
        "gap_f1_macro",
    ]
    summary[overfit_cols].to_csv(run_dir / "overfit_check_summary.csv", index=False)

    (run_dir / "run_info.txt").write_text(
        "\n".join(
            [
                "Classifier: sklearn.naive_bayes.GaussianNB",
                "Parameters: priors=None, var_smoothing=1e-9 (scikit-learn defaults)",
                "Classifier random_state: not applicable; GaussianNB is deterministic.",
                "Input splits: existing CSV files across 60:40, 70:30, 80:20.",
                "Feature variants evaluated: scaled (StandardScaler baseline), pca, lda.",
                "Overfit/Underfit check: evaluated on both X_train and X_test (see overfit_check_summary.csv).",
                "Test-set tuning: none.",
                f"Python: {platform.python_version()}",
                f"scikit-learn: {sklearn.__version__}",
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    print("=== BẢNG ĐỐI CHIẾU TRAIN VS TEST (OVERFIT / UNDERFIT CHECK) ===")
    print(
        summary[overfit_cols].to_string(
            index=False, float_format=lambda value: f"{value:.6f}"
        )
    )
    print(
        f"\nToàn bộ kết quả và file báo cáo đã lưu tại: {run_dir.relative_to(PROJECT_ROOT)}"
    )


if __name__ == "__main__":
    main()

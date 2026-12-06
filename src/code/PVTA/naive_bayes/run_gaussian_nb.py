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

# 3 kịch bản theo yêu cầu: Dữ liệu gốc (đã chuẩn hóa), PCA, LDA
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
        raise ValueError(f"Tên hoặc thứ tự đặc trưng train-test không khớp tại {x_train_path.name}")
    if not all(pd.api.types.is_numeric_dtype(dtype) for dtype in X_train.dtypes):
        raise TypeError(f"Có đặc trưng train không phải kiểu số tại {x_train_path.name}")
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


def evaluate_predictions(y_true: pd.Series, y_pred: np.ndarray) -> dict:
    p_macro, r_macro, f1_macro, _ = precision_recall_fscore_support(
        y_true, y_pred, labels=CLASS_LABELS, average="macro", zero_division=0
    )
    p_weighted, r_weighted, f1_weighted, _ = precision_recall_fscore_support(
        y_true, y_pred, labels=CLASS_LABELS, average="weighted", zero_division=0
    )
    return {
        "accuracy": accuracy_score(y_true, y_pred),
        "precision_macro": p_macro,
        "recall_macro": r_macro,
        "f1_macro": f1_macro,
        "precision_weighted": p_weighted,
        "recall_weighted": r_weighted,
        "f1_weighted": f1_weighted,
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

    # Dự đoán trên cả tập Train (kiểm tra Overfit/Underfit) và tập Test
    y_train_pred = model.predict(X_train)

    start = time.perf_counter()
    y_test_pred = model.predict(X_test)
    predict_seconds = time.perf_counter() - start

    train_metrics = evaluate_predictions(y_train, y_train_pred)
    test_metrics = evaluate_predictions(y_test, y_test_pred)

    acc_gap = train_metrics["accuracy"] - test_metrics["accuracy"]
    f1_gap = train_metrics["f1_macro"] - test_metrics["f1_macro"]

    train_report = classification_report(
        y_train,
        y_train_pred,
        labels=CLASS_LABELS,
        target_names=CLASS_NAMES,
        digits=4,
        zero_division=0,
    )
    test_report = classification_report(
        y_test,
        y_test_pred,
        labels=CLASS_LABELS,
        target_names=CLASS_NAMES,
        digits=4,
        zero_division=0,
    )

    test_matrix = confusion_matrix(y_test, y_test_pred, labels=CLASS_LABELS)
    train_matrix = confusion_matrix(y_train, y_train_pred, labels=CLASS_LABELS)
    out_suffix = f"{train_percent}_{test_percent}_{variant_key}"

    report_text = (
        f"GaussianNB | Train {train_percent}% / Test {test_percent}% | Dữ liệu: {variant_desc}
"
        f"Số dòng train: {len(X_train)}; số dòng test: {len(X_test)}; "
        f"số đặc trưng: {X_train.shape[1]}
"
        f"Thời gian huấn luyện (giây): {train_seconds:.6f}
"
        f"Thời gian dự đoán test (giây): {predict_seconds:.6f}
"
        f"Train Accuracy: {train_metrics['accuracy']:.4f} | "
        f"Test Accuracy: {test_metrics['accuracy']:.4f} | "
        f"Chênh lệch (Train - Test): {acc_gap:+.4f}
"
        f"Train Macro-F1: {train_metrics['f1_macro']:.4f} | "
        f"Test Macro-F1: {test_metrics['f1_macro']:.4f} | "
        f"Chênh lệch (Train - Test): {f1_gap:+.4f}

"
        f"================ BÁO CÁO TRÊN TẬP TEST ================
"
        f"{test_report}
"
        f"================ BÁO CÁO TRÊN TẬP TRAIN ===============
"
        f"{train_report}"
    )
    (results_dir / f"classification_report_{out_suffix}.txt").write_text(
        report_text, encoding="utf-8"
    )

    pd.DataFrame(
        test_matrix,
        index=[f"Actual_{name}" for name in CLASS_NAMES],
        columns=[f"Predicted_{name}" for name in CLASS_NAMES],
    ).to_csv(results_dir / f"confusion_matrix_test_{out_suffix}.csv", index_label="actual")

    pd.DataFrame(
        train_matrix,
        index=[f"Actual_{name}" for name in CLASS_NAMES],
        columns=[f"Predicted_{name}" for name in CLASS_NAMES],
    ).to_csv(results_dir / f"confusion_matrix_train_{out_suffix}.csv", index_label="actual")

    # Vẽ ma trận nhầm lẫn song song: Trái = Train, Phải = Test
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))

    disp_train = ConfusionMatrixDisplay(
        confusion_matrix=train_matrix, display_labels=CLASS_NAMES
    )
    disp_train.plot(cmap="Greens", values_format="d", colorbar=False, ax=axes[0])
    axes[0].set_title(
        f"Train ({train_percent}%) | Acc={train_metrics['accuracy']:.3f}"
    )
    axes[0].set_xlabel("Predicted class")
    axes[0].set_ylabel("Actual class")

    disp_test = ConfusionMatrixDisplay(
        confusion_matrix=test_matrix, display_labels=CLASS_NAMES
    )
    disp_test.plot(cmap="Blues", values_format="d", colorbar=False, ax=axes[1])
    axes[1].set_title(
        f"Test ({test_percent}%) | Acc={test_metrics['accuracy']:.3f}"
    )
    axes[1].set_xlabel("Predicted class")
    axes[1].set_ylabel("Actual class")

    fig.suptitle(
        f"GaussianNB | {train_percent}%/{test_percent}% ({variant_key}) | Gap={acc_gap:+.3f}",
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
        "acc_gap_train_minus_test": acc_gap,
        "train_f1_macro": train_metrics["f1_macro"],
        "test_f1_macro": test_metrics["f1_macro"],
        "f1_gap_train_minus_test": f1_gap,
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

    # Xuất thêm bảng rút gọn chuyên phục vụ kiểm tra Overfit / Underfit
    overfit_cols = [
        "train_test_ratio",
        "feature_set",
        "n_features",
        "train_accuracy",
        "test_accuracy",
        "acc_gap_train_minus_test",
        "train_f1_macro",
        "test_f1_macro",
        "f1_gap_train_minus_test",
    ]
    overfit_summary = summary[overfit_cols]
    overfit_summary.to_csv(run_dir / "overfit_underfit_check.csv", index=False)

    (run_dir / "run_info.txt").write_text(
        "
".join(
            [
                "Classifier: sklearn.naive_bayes.GaussianNB",
                "Parameters: priors=None, var_smoothing=1e-9 (scikit-learn defaults)",
                "Classifier random_state: not applicable; GaussianNB is deterministic.",
                "Input splits: existing CSV files across 60:40, 70:30, 80:20.",
                "Feature variants evaluated: scaled (StandardScaler baseline), pca, lda.",
                "Overfit/Underfit check: evaluated both X_train and X_test predictions.",
                "Test-set tuning: none.",
                f"Python: {platform.python_version()}",
                f"scikit-learn: {sklearn.__version__}",
            ]
        )
        + "
",
        encoding="utf-8",
    )

    print("=== TỔNG HỢP KIỂM TRA OVERFIT / UNDERFIT (TRAIN VS TEST) ===")
    print(
        overfit_summary.to_string(
            index=False, float_format=lambda value: f"{value:.6f}"
        )
    )
    print(f"\nToàn bộ kết quả đã lưu tại: {run_dir.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()

"""
Tune siêu tham số C cho SVM kernel Linear trên scaled, PCA và LDA.
- Chỉ dùng kernel="linear" (không có tham số gamma).
- PCA và LDA nằm trong Pipeline nên mỗi fold của 5-fold CV tự fit riêng (chống data leakage).
- Lưu đầy đủ cv_*.csv (tất cả giá trị C) và báo cáo/confusion matrix cho giá trị C tốt nhất.
"""

from __future__ import annotations

import time
from datetime import datetime
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.svm import SVC

# ================= CẤU HÌNH =================
TUNE_SPLITS = [(60, 40), (70, 30), (80, 20)]
SPACES = ["scaled", "pca", "lda"]

# Lưới C trải rộng theo thang logarithmic
C_GRID = [0.001, 0.01, 0.05, 0.1, 0.5, 1.0, 5.0, 10.0]

TOLERANCE = 0.002  # trong các C kém C tốt nhất <= 0.002, chọn C có gap nhỏ nhất
CLASS_LABELS = [0, 1, 2]
CLASS_NAMES = ["Thấp", "Trung bình", "Cao"]


def find_project_root() -> Path:
    for parent in Path(__file__).resolve().parents:
        if (parent / "src" / "datasets").is_dir():
            return parent
    raise FileNotFoundError("Không tìm thấy thư mục src/datasets ở các cấp cha.")


PROJECT_ROOT = find_project_root()
DATASET_ROOT = PROJECT_ROOT / "src" / "datasets"
RESULTS_ROOT = PROJECT_ROOT / "src" / "results" / "PTA" / "svm"


def load_split(train_pct: int, test_pct: int):
    folder = DATASET_ROOT / f"v2_{train_pct}{test_pct}"
    X_train = pd.read_csv(folder / f"X_train_{train_pct}_scaled.csv")
    X_test = pd.read_csv(folder / f"X_test_{test_pct}_scaled.csv")
    y_train = pd.read_csv(folder / f"y_train_{train_pct}.csv")["Salary_Class"]
    y_test = pd.read_csv(folder / f"y_test_{test_pct}.csv")["Salary_Class"]

    if not X_train.columns.equals(X_test.columns):
        raise ValueError(f"Cột train/test không khớp tại {folder}")
    if len(X_train) != len(y_train) or len(X_test) != len(y_test):
        raise ValueError(f"Số dòng X và y không khớp tại {folder}")
    if X_train.isna().any().any() or X_test.isna().any().any():
        raise ValueError(f"Có giá trị thiếu tại {folder}")
    return X_train, X_test, y_train, y_test


def make_pipe(space: str) -> Pipeline:
    if space == "scaled":
        reducer = "passthrough"
    elif space == "pca":
        reducer = PCA(n_components=0.95, random_state=42)
    elif space == "lda":
        reducer = LinearDiscriminantAnalysis()
    else:
        raise ValueError(f"Không gian không hợp lệ: {space}")

    svm = SVC(kernel="linear", cache_size=200)
    return Pipeline([("reduce", reducer), ("svm", svm)])


def pick_best(cv_results) -> int:
    """Trong các giá trị C có điểm val gần tốt nhất, chọn C có gap train-val nhỏ nhất."""
    val = np.asarray(cv_results["mean_test_score"])
    gap = np.asarray(cv_results["mean_train_score"]) - val
    candidates = np.flatnonzero(val >= val.max() - TOLERANCE)
    return int(candidates[np.argmin(gap[candidates])])


def evaluate(model: Pipeline, data, split: str, space: str, out_dir: Path) -> dict:
    X_train, X_test, y_train, y_test = data
    pred_train = model.predict(X_train)
    pred_test = model.predict(X_test)

    svm = model.named_steps["svm"]
    reducer = model.named_steps["reduce"]
    if reducer == "passthrough":
        n_features = X_train.shape[1]
    elif space == "pca":
        n_features = reducer.n_components_
    else:
        n_features = reducer.transform(X_train[:1]).shape[1]

    row = {
        "split": split,
        "space": space,
        "n_features": int(n_features),
        "C": float(svm.C),
        "n_support_vectors": int(svm.n_support_.sum()),
        "train_accuracy": accuracy_score(y_train, pred_train),
        "test_accuracy": accuracy_score(y_test, pred_test),
        "train_f1_macro": f1_score(y_train, pred_train, average="macro"),
        "test_f1_macro": f1_score(y_test, pred_test, average="macro"),
    }
    row["gap_accuracy"] = row["train_accuracy"] - row["test_accuracy"]
    row["gap_f1_macro"] = row["train_f1_macro"] - row["test_f1_macro"]

    name = f"{split.replace(':', '_')}_{space}_linear_tuned"

    report = "\n".join(
        f"[{title}]\n"
        + classification_report(
            y, p, labels=CLASS_LABELS, target_names=CLASS_NAMES, digits=4
        )
        for title, y, p in [("TEST", y_test, pred_test), ("TRAIN", y_train, pred_train)]
    )
    (out_dir / f"report_{name}.txt").write_text(report, encoding="utf-8")

    pd.DataFrame({"actual": y_test, "predicted": pred_test}).to_csv(
        out_dir / f"predictions_{name}.csv", index=False
    )

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.4))
    for ax, title, y, p in [
        (axes[0], "Train", y_train, pred_train),
        (axes[1], "Test", y_test, pred_test),
    ]:
        ConfusionMatrixDisplay(
            confusion_matrix(y, p, labels=CLASS_LABELS), display_labels=CLASS_NAMES
        ).plot(ax=ax, cmap="Blues", values_format="d", colorbar=False)
        ax.set_title(f"{title} | Acc={accuracy_score(y, p):.3f}")
    fig.suptitle(f"{name} (C={svm.C})")
    fig.tight_layout()
    fig.savefig(out_dir / f"confusion_{name}.png", dpi=160)
    plt.close(fig)
    return row


def tune(data, split: str, space: str, out_dir: Path) -> dict:
    X_train, _, y_train, _ = data
    search = GridSearchCV(
        make_pipe(space),
        {"svm__C": C_GRID},
        scoring="f1_macro",
        cv=StratifiedKFold(5, shuffle=True, random_state=42),
        refit=pick_best,
        return_train_score=True,
        n_jobs=-1,
        verbose=1,
    )
    start = time.perf_counter()
    search.fit(X_train, y_train)
    seconds = time.perf_counter() - start

    tag = f"{split.replace(':', '_')}_{space}_linear"
    pd.DataFrame(search.cv_results_).to_csv(out_dir / f"cv_{tag}.csv", index=False)

    best = search.best_index_
    C = search.best_params_["svm__C"]
    val = search.cv_results_["mean_test_score"][best]
    gap = search.cv_results_["mean_train_score"][best] - val
    print(
        f"[TUNE LINEAR {split} {space}] C={C} | val_f1={val:.4f} gap_f1={gap:.4f} ({seconds:.1f}s)"
    )

    if C in (min(C_GRID), max(C_GRID)):
        print("  -> C vẫn nằm ở mép lưới, cân nhắc mở rộng thêm.")

    row = evaluate(search.best_estimator_, data, split, space, out_dir)
    row.update(cv_f1_macro=val, cv_gap=gap, tune_seconds=seconds)
    return row


def main() -> None:
    out_dir = RESULTS_ROOT / datetime.now().strftime("tune_linear_%Y%m%d_%H%M%S")
    out_dir.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []

    for train_pct, test_pct in TUNE_SPLITS:
        data = load_split(train_pct, test_pct)
        split = f"{train_pct}:{test_pct}"
        for space in SPACES:
            rows.append(tune(data, split, space, out_dir))
            pd.DataFrame(rows).to_csv(out_dir / "metrics_summary.csv", index=False)

    cols = [
        "split",
        "space",
        "n_features",
        "C",
        "train_accuracy",
        "test_accuracy",
        "gap_accuracy",
        "train_f1_macro",
        "test_f1_macro",
        "gap_f1_macro",
        "tune_seconds",
    ]
    print("\n=== KẾT QUẢ TUNE C CHO SVM LINEAR ===")
    print(pd.DataFrame(rows)[cols].to_string(index=False))
    print(f"\nKết quả lưu tại: {out_dir}")


if __name__ == "__main__":
    main()

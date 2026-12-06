from __future__ import annotations

from datetime import datetime
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import ListedColormap
from sklearn.metrics import accuracy_score
from sklearn.naive_bayes import GaussianNB

PROJECT_ROOT = Path(__file__).resolve().parents[4]
DATASET_ROOT = PROJECT_ROOT / "src" / "datasets"
RESULTS_ROOT = PROJECT_ROOT / "src" / "results" / "PVTA" / "naive_bayes"

EXPERIMENTS = [
    ("6040", 60, 40),
    ("7030", 70, 30),
    ("8020", 80, 20),
]

CLASS_NAMES = ["Thấp (0)", "Trung bình (1)", "Cao (2)"]
# Bảng màu đồng bộ xanh dương - cam - đỏ với phần trực quan hóa LDA trước đó
REGION_CMAP = ListedColormap(["#3498db", "#f39c12", "#e74c3c"])
POINT_COLORS = ["#1f77b4", "#e67e22", "#c0392b"]


def plot_gnb_lda_boundary(
    folder_name: str,
    train_percent: int,
    test_percent: int,
    out_dir: Path,
) -> None:
    folder = DATASET_ROOT / folder_name
    x_train_path = folder / f"X_train{train_percent}_lda.csv"
    x_test_path = folder / f"X_test{test_percent}_lda.csv"
    y_train_path = folder / f"y_train{train_percent}.csv"
    y_test_path = folder / f"y_test{test_percent}.csv"

    for p in (x_train_path, x_test_path, y_train_path, y_test_path):
        if not p.exists():
            raise FileNotFoundError(f"Không tìm thấy file dữ liệu: {p}")

    X_train_lda = pd.read_csv(x_train_path).to_numpy(dtype=float)
    X_test_lda = pd.read_csv(x_test_path).to_numpy(dtype=float)
    y_train = pd.read_csv(y_train_path)["Salary_Class"].to_numpy(dtype=int)
    y_test = pd.read_csv(y_test_path)["Salary_Class"].to_numpy(dtype=int)

    if X_train_lda.shape[1] != 2 or X_test_lda.shape[1] != 2:
        raise ValueError(
            f"Dữ liệu LDA tại {folder_name} phải có đúng 2 chiều (LD1, LD2)"
        )

    # Huấn luyện GaussianNB trên không gian 2D của LDA
    gnb = GaussianNB()
    gnb.fit(X_train_lda, y_train)
    test_acc = accuracy_score(y_test, gnb.predict(X_test_lda))

    # Tạo lưới tọa độ 2D bao phủ toàn bộ điểm dữ liệu
    x_min, x_max = X_test_lda[:, 0].min() - 0.5, X_test_lda[:, 0].max() + 0.5
    y_min, y_max = X_test_lda[:, 1].min() - 0.5, X_test_lda[:, 1].max() + 0.5
    xx, yy = np.meshgrid(
        np.linspace(x_min, x_max, 350),
        np.linspace(y_min, y_max, 350),
    )

    # Dự đoán nhãn và xác suất hậu nghiệm trên toàn bộ lưới 2D
    grid = np.c_[xx.ravel(), yy.ravel()]
    Z = gnb.predict(grid).reshape(xx.shape)
    probs = gnb.predict_proba(grid)
    max_prob = probs.max(axis=1).reshape(xx.shape)

    fig, ax = plt.subplots(figsize=(8.5, 6.2))

    # 1. Tô nền vùng phân lớp (đường cong bậc 2 đặc trưng của GaussianNB)
    ax.contourf(xx, yy, Z, levels=[-0.5, 0.5, 1.5, 2.5], alpha=0.22, cmap=REGION_CMAP)

    # 2. Vẽ đường đồng mức xác suất tin cậy (0.5, 0.7, 0.9)
    contour = ax.contour(
        xx,
        yy,
        max_prob,
        levels=[0.5, 0.7, 0.9],
        colors="#2c3e50",
        linestyles="--",
        linewidths=0.9,
    )
    ax.clabel(contour, inline=True, fontsize=8.5, fmt="P=%.1f")

    # 3. Vẽ các điểm dữ liệu tập Test theo từng lớp
    for cls_idx, (cls_label, color) in enumerate(zip(CLASS_NAMES, POINT_COLORS)):
        mask = y_test == cls_idx
        ax.scatter(
            X_test_lda[mask, 0],
            X_test_lda[mask, 1],
            c=color,
            label=cls_label,
            s=14,
            alpha=0.72,
            edgecolors="none",
        )

    ax.set_xlabel("LD1 (Trục phân biệt tuyến tính 1)", fontsize=10.5)
    ax.set_ylabel("LD2 (Trục phân biệt tuyến tính 2)", fontsize=10.5)
    ax.set_title(
        f"Ranh giới quyết định & Đường đồng mức xác suất GaussianNB (LDA 2D)\n"
        f"Tỷ lệ Train/Test: {train_percent}%/{test_percent}% | Test Accuracy = {test_acc:.4f}",
        fontweight="bold",
        fontsize=11,
    )
    ax.legend(title="Nhãn thực tế (Test)", loc="best", frameon=True, markerscale=1.6)
    ax.grid(True, linestyle=":", alpha=0.4)

    fig.tight_layout()
    out_file = out_dir / f"gnb_lda_decision_boundary_{train_percent}_{test_percent}.png"
    fig.savefig(out_file, dpi=220, bbox_inches="tight")
    plt.close(fig)
    print(f"Đã xuất ảnh: {out_file.relative_to(PROJECT_ROOT)}")


def main() -> None:
    RESULTS_ROOT.mkdir(parents=True, exist_ok=True)
    out_dir = RESULTS_ROOT / datetime.now().strftime("decision_boundary_%Y%m%d_%H%M%S")
    out_dir.mkdir()

    for folder_name, train_percent, test_percent in EXPERIMENTS:
        plot_gnb_lda_boundary(folder_name, train_percent, test_percent, out_dir)


if __name__ == "__main__":
    main()

"""
Giảm chiều PCA & LDA từ dữ liệu đã chuẩn hóa (_scaled.csv) phục vụ trực quan hóa
và phân tích báo cáo (Mục 2.2: Scree plot, Pairwise scatter plot, Loadings, LDA 2D).
"""

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.decomposition import PCA
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis as LDA

# Cấu hình đường dẫn (lấy tỷ lệ 70/30 làm tập chuẩn để trực quan hóa báo cáo)
RATIO_DIR = Path("./src/datasets/v2_7030")
OUT_FIG_DIR = Path("./src/reports/CK/figures_dim_reduction")
OUT_FIG_DIR.mkdir(parents=True, exist_ok=True)

LABEL_NAMES = {0: "Low", 1: "Medium", 2: "High"}
PALETTE = {"Low": "#3498db", "Medium": "#f39c12", "High": "#e74c3c"}


def main() -> None:
    # 1. Đọc dữ liệu đã qua StandardScaler và nhãn tương ứng
    X_train_scaled = pd.read_csv(RATIO_DIR / "X_train_70_scaled.csv")
    y_train = pd.read_csv(RATIO_DIR / "y_train_70.csv").values.ravel()
    y_labels = pd.Series(y_train).map(LABEL_NAMES)
    feature_names = X_train_scaled.columns.tolist()

    # ==========================================================================
    # PHẦN A: PCA (Lấy 6 thành phần chính đầu tiên để trực quan hóa)
    # ==========================================================================
    pca_full = PCA(random_state=42)
    pca_full.fit(X_train_scaled)

    evr = pca_full.explained_variance_ratio_
    cum_evr = np.cumsum(evr)
    n_90 = int(np.argmax(cum_evr >= 0.90) + 1)
    n_95 = int(np.argmax(cum_evr >= 0.95) + 1)

    # Biểu đồ 1: Scree Plot & Phương sai tích lũy (Explained Variance)
    fig, ax1 = plt.subplots(figsize=(10, 5))
    x_idx = np.arange(1, len(evr) + 1)
    ax1.bar(
        x_idx[:25],
        evr[:25] * 100,
        alpha=0.7,
        color="#2980b9",
        label="Phương sai từng PC (%)",
    )
    ax1.set_xlabel("Thành phần chính (Principal Component)")
    ax1.set_ylabel("Phương sai giải thích (%)", color="#2980b9")

    ax2 = ax1.twinx()
    ax2.plot(
        x_idx[:25],
        cum_evr[:25] * 100,
        color="#c0392b",
        marker="o",
        markersize=4,
        label="Tích lũy (%)",
    )
    ax2.axhline(
        90, color="gray", linestyle="--", linewidth=1, label=f"Ngưỡng 90% ({n_90} PCs)"
    )
    ax2.set_ylabel("Phương sai tích lũy (%)", color="#c0392b")

    plt.title(
        f"PCA Explained Variance (Top 25 PCs) | 90% tại {n_90} PCs, 95% tại {n_95} PCs"
    )
    fig.tight_layout()
    plt.savefig(OUT_FIG_DIR / "1_pca_scree_plot.png", dpi=200)
    plt.close()

    # Trích xuất 6 thành phần đầu (PC1 -> PC6)
    n_vis = 6
    X_pca6 = pca_full.transform(X_train_scaled)[:, :n_vis]
    pc_cols = [f"PC{i + 1}" for i in range(n_vis)]
    df_pca6 = pd.DataFrame(X_pca6, columns=pc_cols)
    df_pca6["Salary_Class"] = y_labels.values

    # Biểu đồ 2: Pairwise Scatter Plot cho từng cặp trong 4 thành phần đầu (PC1 - PC4)
    pair_grid = sns.pairplot(
        df_pca6,
        vars=["PC1", "PC2", "PC3", "PC4"],
        hue="Salary_Class",
        hue_order=["Low", "Medium", "High"],
        palette=PALETTE,
        plot_kws={"alpha": 0.45, "s": 14, "edgecolor": "none"},
        diag_kind="kde",
    )
    pair_grid.fig.suptitle(
        "Trực quan hóa từng cặp 2 thành phần chính (PC1 - PC4) theo Mức lương", y=1.02
    )
    pair_grid.savefig(OUT_FIG_DIR / "2_pca_pairplot_pc1_pc4.png", dpi=200)
    plt.close()

    # Biểu đồ 3: Chi tiết cặp PC1 vs PC2 & PC5 vs PC6
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))
    for ax, (c1, c2) in zip(axes, [("PC1", "PC2"), ("PC5", "PC6")]):
        sns.scatterplot(
            data=df_pca6,
            x=c1,
            y=c2,
            hue="Salary_Class",
            hue_order=["Low", "Medium", "High"],
            palette=PALETTE,
            alpha=0.5,
            s=18,
            edgecolor="none",
            ax=ax,
        )
        var1 = evr[int(c1[2:]) - 1] * 100
        var2 = evr[int(c2[2:]) - 1] * 100
        ax.set_title(f"{c1} ({var1:.2f}%) vs {c2} ({var2:.2f}%)")
    plt.tight_layout()
    plt.savefig(OUT_FIG_DIR / "3_pca_2d_pairs.png", dpi=200)
    plt.close()

    # Biểu đồ 4: Boxplot quan hệ giữa PC1..PC4 với nhãn lương
    fig, axes = plt.subplots(1, 4, figsize=(16, 4.5))
    for ax, pc in zip(axes, ["PC1", "PC2", "PC3", "PC4"]):
        sns.boxplot(
            data=df_pca6,
            x="Salary_Class",
            y=pc,
            order=["Low", "Medium", "High"],
            palette=PALETTE,
            ax=ax,
        )
        ax.set_title(f"Phân phối {pc} theo Lương")
        ax.set_xlabel("")
    plt.tight_layout()
    plt.savefig(OUT_FIG_DIR / "4_pca_salary_boxplot.png", dpi=200)
    plt.close()

    # ==========================================================================
    # PHẦN B: LDA (Giảm chiều có giám sát xuống 2 chiều LD1, LD2)
    # ==========================================================================
    lda = LDA(n_components=2)
    X_lda = lda.fit_transform(X_train_scaled, y_train)
    lda_evr = lda.explained_variance_ratio_

    df_lda = pd.DataFrame(X_lda, columns=["LD1", "LD2"])
    df_lda["Salary_Class"] = y_labels.values

    # Biểu đồ 5: Scatter Plot 2D của LDA (So sánh trực tiếp khả năng phân tách với PCA)
    plt.figure(figsize=(8, 6))
    sns.scatterplot(
        data=df_lda,
        x="LD1",
        y="LD2",
        hue="Salary_Class",
        hue_order=["Low", "Medium", "High"],
        palette=PALETTE,
        alpha=0.55,
        s=20,
        edgecolor="none",
    )
    plt.title(
        f"LDA 2D Projection | LD1 ({lda_evr[0] * 100:.2f}%) vs LD2 ({lda_evr[1] * 100:.2f}%)"
    )
    plt.tight_layout()
    plt.savefig(OUT_FIG_DIR / "5_lda_2d_scatter.png", dpi=200)
    plt.close()

    # ==========================================================================
    # PHẦN C: XUẤT BẢNG THỐNG KÊ & LOADINGS ĐỂ VIẾT BÁO CÁO
    # ==========================================================================
    loadings = pd.DataFrame(
        pca_full.components_[:n_vis].T,
        index=feature_names,
        columns=pc_cols,
    )
    top_loadings = {}
    for pc in pc_cols:
        # 1. Xếp hạng theo độ lớn (trị tuyệt đối) để lấy đúng tên Top 5 đặc trưng
        top_idx = loadings[pc].abs().sort_values(ascending=False).head(5).index
        # 2. Lấy giá trị gốc (giữ nguyên dấu + / -) của Top 5 đó
        top_loadings[pc] = loadings.loc[top_idx, pc].round(5).to_dict()

    summary = {
        "total_features": len(feature_names),
        "pca_components_for_90_pct": n_90,
        "pca_components_for_95_pct": n_95,
        "pca_top6_variance_ratio": {
            f"PC{i + 1}": round(float(evr[i]), 5) for i in range(n_vis)
        },
        "pca_top6_stats": df_pca6[pc_cols]
        .describe()
        .T[["mean", "std", "min", "50%", "max"]]
        .round(4)
        .to_dict(),
        "pca_top5_contributing_features": top_loadings,
        "lda_variance_ratio": {
            "LD1": round(float(lda_evr[0]), 5),
            "LD2": round(float(lda_evr[1]), 5),
        },
        "lda_stats": df_lda[["LD1", "LD2"]]
        .describe()
        .T[["mean", "std", "min", "50%", "max"]]
        .round(4)
        .to_dict(),
    }

    with open(OUT_FIG_DIR / "dim_reduction_report.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    print(f"Hoàn tất! Đã lưu 5 biểu đồ và báo cáo JSON vào: {OUT_FIG_DIR}")


if __name__ == "__main__":
    main()

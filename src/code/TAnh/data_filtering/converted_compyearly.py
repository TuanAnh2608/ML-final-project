from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

# 1. Cấu hình đường dẫn dữ liệu và thư mục lưu ảnh
DATA_PATH = Path(
    "./src/datasets/results.csv"
)  # Đổi sang file trước khi lọc ngưỡng trần 1M$ nếu cần
OUT_FIG_DIR = Path("./src/reports/original-data/figures_salary_outliers")
OUT_FIG_DIR.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(DATA_PATH, low_memory=False)
df["ConvertedCompYearly"] = pd.to_numeric(df["ConvertedCompYearly"], errors="coerce")

# Lọc các bản ghi có lương trên 1.000.000 USD
over_1m = df[df["ConvertedCompYearly"] > 1_000_000].copy()

print(f"Tổng số mẫu có ConvertedCompYearly > 1M$: {len(over_1m)}")
if over_1m.empty:
    print(
        "Không có bản ghi nào > 1M$ trong file này (có thể file đã được lọc ngưỡng trần 1M$)."
    )
else:
    sns.set_theme(style="whitegrid", font_scale=1.1)

    # Chuẩn bị dữ liệu phân nhóm
    bins = [1e6, 2e6, 5e6, 1e7, 1e8, np.inf]
    labels = ["1M - 2M$", "2M - 5M$", "5M - 10M$", "10M - 100M$", "> 100M$"]
    over_1m["Salary_Bucket"] = pd.cut(
        over_1m["ConvertedCompYearly"], bins=bins, labels=labels
    )
    bucket_counts = over_1m["Salary_Bucket"].value_counts().reindex(labels)

    # =========================================================================
    # HÌNH 1: Histogram phân bố lương > 1M$ theo thang Log10
    # =========================================================================
    fig1, ax1 = plt.subplots(figsize=(8, 5))
    sns.histplot(
        data=over_1m,
        x="ConvertedCompYearly",
        bins=30,
        log_scale=True,
        kde=True,
        color="#e74c3c",
        ax=ax1,
    )
    ax1.set_title(
        "Phân bố lương ConvertedCompYearly > 1M$ (Thang Log10)", fontweight="bold"
    )
    ax1.set_xlabel("ConvertedCompYearly (USD - Log scale)")
    ax1.set_ylabel("Số lượng mẫu")
    fig1.tight_layout()
    fig1.savefig(OUT_FIG_DIR / "1_salary_over_1m_log_hist.png", dpi=300)
    plt.close(fig1)

    # =========================================================================
    # HÌNH 2: Biểu đồ cột số lượng bản ghi theo từng khoảng vượt ngưỡng 1M$
    # =========================================================================
    fig2, ax2 = plt.subplots(figsize=(8, 5))
    sns.barplot(
        x=bucket_counts.index,
        y=bucket_counts.values,
        palette="Reds_r",
        hue=bucket_counts.index,
        legend=False,
        ax=ax2,
    )
    ax2.set_title("Số lượng bản ghi theo các khoảng lương > 1M$", fontweight="bold")
    ax2.set_xlabel("Khoảng lương (USD/năm)")
    ax2.set_ylabel("Số lượng mẫu")
    for i, v in enumerate(bucket_counts.values):
        ax2.text(
            i,
            v + max(bucket_counts.values) * 0.015,
            str(v),
            ha="center",
            fontweight="bold",
        )
    fig2.tight_layout()
    fig2.savefig(OUT_FIG_DIR / "2_salary_over_1m_buckets.png", dpi=300)
    plt.close(fig2)

    # =========================================================================
    # HÌNH 3: Top 10 quốc gia (hoặc Boxplot nếu không có cột Country)
    # =========================================================================
    fig3, ax3 = plt.subplots(figsize=(8, 5))
    if "Country" in over_1m.columns:
        top_countries = over_1m["Country"].value_counts().head(10)
        sns.barplot(
            x=top_countries.values,
            y=top_countries.index,
            palette="viridis",
            hue=top_countries.index,
            legend=False,
            ax=ax3,
        )
        ax3.set_title("Top 10 quốc gia có bản ghi lương > 1M$", fontweight="bold")
        ax3.set_xlabel("Số lượng mẫu")
        ax3.set_ylabel("Quốc gia")
        for i, v in enumerate(top_countries.values):
            ax3.text(
                v + max(top_countries.values) * 0.01,
                i,
                str(v),
                va="center",
                fontweight="bold",
            )
        fig3_name = "3_salary_over_1m_top_countries.png"
    else:
        sns.boxplot(
            x=over_1m["ConvertedCompYearly"], log_scale=True, color="#e74c3c", ax=ax3
        )
        ax3.set_title(
            "Boxplot lương ConvertedCompYearly > 1M$ (Log scale)", fontweight="bold"
        )
        ax3.set_xlabel("ConvertedCompYearly (USD - Log scale)")
        fig3_name = "3_salary_over_1m_boxplot.png"
    fig3.tight_layout()
    fig3.savefig(OUT_FIG_DIR / fig3_name, dpi=300)
    plt.close(fig3)

    # =========================================================================
    # HÌNH 4 (Tùy chọn): Ảnh ghép 3 biểu đồ trên cùng 1 hàng để đưa vào Slide
    # =========================================================================
    fig_all, axes = plt.subplots(1, 3, figsize=(18, 5))
    sns.histplot(
        data=over_1m,
        x="ConvertedCompYearly",
        bins=30,
        log_scale=True,
        kde=True,
        color="#e74c3c",
        ax=axes[0],
    )
    axes[0].set_title("Phân bố lương > 1M$ (Log10)", fontweight="bold")
    axes[0].set_xlabel("ConvertedCompYearly (USD)")
    axes[0].set_ylabel("Số lượng mẫu")

    sns.barplot(
        x=bucket_counts.index,
        y=bucket_counts.values,
        palette="Reds_r",
        hue=bucket_counts.index,
        legend=False,
        ax=axes[1],
    )
    axes[1].set_title("Số lượng theo khoảng vượt 1M$", fontweight="bold")
    axes[1].set_xlabel("Khoảng lương (USD/năm)")
    axes[1].set_ylabel("Số lượng mẫu")
    axes[1].tick_params(axis="x", rotation=20)
    for i, v in enumerate(bucket_counts.values):
        axes[1].text(
            i,
            v + max(bucket_counts.values) * 0.015,
            str(v),
            ha="center",
            fontweight="bold",
        )

    if "Country" in over_1m.columns:
        sns.barplot(
            x=top_countries.values,
            y=top_countries.index,
            palette="viridis",
            hue=top_countries.index,
            legend=False,
            ax=axes[2],
        )
        axes[2].set_title("Top 10 quốc gia có lương > 1M$", fontweight="bold")
        axes[2].set_xlabel("Số lượng mẫu")
        axes[2].set_ylabel("Quốc gia")
    else:
        sns.boxplot(
            x=over_1m["ConvertedCompYearly"],
            log_scale=True,
            color="#e74c3c",
            ax=axes[2],
        )
        axes[2].set_title("Boxplot lương > 1M$ (Log scale)", fontweight="bold")

    fig_all.tight_layout()
    fig_all.savefig(OUT_FIG_DIR / "0_salary_over_1m_combined.png", dpi=300)
    plt.close(fig_all)

    print(f"Đã lưu thành công tất cả các biểu đồ tại thư mục: {OUT_FIG_DIR.resolve()}")

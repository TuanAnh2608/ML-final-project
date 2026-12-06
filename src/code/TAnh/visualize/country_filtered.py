import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

# 1. Đọc dữ liệu sau Giai đoạn 1 (đã lọc ngoại lai)
df = pd.read_csv("./src/datasets/filtered_data.csv", low_memory=False)

# Thiết lập style rõ nét cho slide thuyết trình
sns.set_theme(style="whitegrid", font_scale=1.15)
fig, axes = plt.subplots(1, 2, figsize=(14, 5.2))

# ==============================================================================
# BIỂU ĐỒ 1: Phân phối lương sau khi lọc (ConvertedCompYearly)
# ==============================================================================
salary = df["ConvertedCompYearly"].dropna()
q33, q67 = salary.quantile([1 / 3, 2 / 3])
median_sal = salary.median()

sns.histplot(
    salary / 1000, bins=50, kde=True, color="#2980b9", edgecolor="white", ax=axes[0]
)
axes[0].axvline(
    median_sal / 1000,
    color="#2c3e50",
    linestyle="-",
    linewidth=1.8,
    label=f"Trung vị: ${median_sal:,.0f}",
)
axes[0].axvline(
    q33 / 1000,
    color="#e67e22",
    linestyle="--",
    linewidth=1.6,
    label=f"Ngưỡng Low/Med (33%): ${q33:,.0f}",
)
axes[0].axvline(
    q67 / 1000,
    color="#c0392b",
    linestyle="--",
    linewidth=1.6,
    label=f"Ngưỡng Med/High (67%): ${q67:,.0f}",
)

axes[0].set_title(
    "Phân phối Lương năm sau khi lọc ($3k - $1M)", fontweight="bold", pad=12
)
axes[0].set_xlabel("Thu nhập quy đổi (Nghìn USD / năm)")
axes[0].set_ylabel("Số lượng lập trình viên")
axes[0].legend(frameon=True, fontsize=9.5)

# ==============================================================================
# BIỂU ĐỒ 2: Phân phối Kinh nghiệm làm việc (WorkExp)
# ==============================================================================
work_exp = df["WorkExp"].dropna()
median_exp = work_exp.median()

sns.histplot(
    work_exp, bins=30, kde=True, color="#27ae60", edgecolor="white", ax=axes[1]
)
axes[1].axvline(
    median_exp,
    color="#2c3e50",
    linestyle="-",
    linewidth=1.8,
    label=f"Trung vị: {median_exp:.0f} năm (Mean: {work_exp.mean():.1f})",
)

axes[1].set_title("Phân phối Kinh nghiệm làm việc (WorkExp)", fontweight="bold", pad=12)
axes[1].set_xlabel("Số năm kinh nghiệm (WorkExp)")
axes[1].set_ylabel("Số lượng lập trình viên")
axes[1].legend(frameon=True, fontsize=10)

plt.tight_layout()
plt.savefig("./src/reports/dist_salary_workexp.png", dpi=300, bbox_inches="tight")
plt.show()

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

# Đọc toàn bộ tập dữ liệu gốc (49.191 dòng x 172 cột)
df_raw = pd.read_csv("./src/datasets/results.csv", low_memory=False)
sns.set_theme(style="whitegrid", font_scale=1.1)

# ==============================================================================
# SLIDE 1: 2 BIỂU ĐỒ LƯƠNG GỐC (usd gốc & log10(usd))
# ==============================================================================
sal_raw = df_raw["ConvertedCompYearly"].dropna()
sal_pos = sal_raw[sal_raw > 0]

fig1, axes1 = plt.subplots(1, 2, figsize=(14, 5.2))

# 1.1. Lương gốc (USD)
axes1[0].hist(sal_raw / 1e6, bins=60, color="#2980b9", edgecolor="white")
axes1[0].set_title("Phân phối lương quy đổi gốc (Triệu USD)", fontweight="bold")
axes1[0].set_xlabel("ConvertedCompYearly (Triệu USD / năm)")
axes1[0].set_ylabel("Số lượng bản ghi")

# 1.2. Phân phối log10(USD)
axes1[1].hist(np.log10(sal_pos), bins=60, color="#16a085", edgecolor="white")
axes1[1].set_title("Phân phối log10(ConvertedCompYearly)", fontweight="bold")
axes1[1].set_xlabel("log10(USD / năm)  [VD: 5 = $100.000]")
axes1[1].set_ylabel("Số lượng bản ghi")

plt.tight_layout()
plt.savefig("./src/reports/intro_salary_2plots.png", dpi=300, bbox_inches="tight")
plt.show()

# ==============================================================================
# SLIDE 2: 4 BIỂU ĐỒ KHÁM PHÁ DỮ LIỆU GỐC (Lưới 2x2)
# ==============================================================================
fig2, axes2 = plt.subplots(2, 2, figsize=(15, 9.5))

# 2.1. Lương < 5.000 USD (đuôi dưới)
sal_under_5k = sal_raw[sal_raw < 5000]
axes2[0, 0].hist(sal_under_5k, bins=40, color="#e67e22", edgecolor="white")
axes2[0, 0].axvline(
    3000, color="#c0392b", linestyle="--", linewidth=1.8, label="Ngưỡng lọc ($3.000)"
)
axes2[0, 0].set_title("1. Đuôi dưới thu nhập: Lương < 5.000 USD/năm", fontweight="bold")
axes2[0, 0].set_xlabel("Thu nhập (USD / năm)")
axes2[0, 0].set_ylabel("Số lượng bản ghi")
axes2[0, 0].legend()

# 2.2. Top 10 ngôn ngữ lập trình (LanguageHaveWorkedWith - tách chuỗi ';')
langs = (
    df_raw["LanguageHaveWorkedWith"]
    .dropna()
    .str.split(";")
    .explode()
    .value_counts()
    .head(10)
)
sns.barplot(
    x=langs.values,
    y=langs.index,
    hue=langs.index,
    palette="Blues_r",
    legend=False,
    ax=axes2[0, 1],
)
axes2[0, 1].set_title(
    "2. Top 10 ngôn ngữ sử dụng (LanguageHaveWorkedWith)", fontweight="bold"
)
axes2[0, 1].set_xlabel("Số lượt chọn")
axes2[0, 1].set_ylabel("")

# 2.3. Top 10 cột có tỷ lệ khuyết thiếu (NaN) cao nhất
na_pct = (df_raw.isna().mean() * 100).sort_values(ascending=False).head(10)
sns.barplot(
    x=na_pct.values,
    y=na_pct.index,
    hue=na_pct.index,
    palette="Reds_r",
    legend=False,
    ax=axes2[1, 0],
)
axes2[1, 0].set_xlim(0, 105)
axes2[1, 0].set_title(
    "3. Top 10 cột có tỷ lệ khuyết thiếu (NaN) cao nhất (%)", fontweight="bold"
)
axes2[1, 0].set_xlabel("Tỷ lệ NaN (%)")
axes2[1, 0].set_ylabel("")

# 2.4. Phân bố trình độ học vấn (EdLevel - biến chưa xuất hiện trước đó)
ed_map = {
    "Bachelor’s degree (B.A., B.S., B.Eng., etc.)": "Cử nhân (Bachelor)",
    "Master’s degree (M.A., M.S., M.Eng., MBA, etc.)": "Thạc sĩ (Master)",
    "Some college/university study without earning a degree": "Đại học (chưa tốt nghiệp)",
    "Secondary school (e.g. American high school, German Realschule or Gymnasium, etc.)": "Trung học phổ thông",
    "Professional degree (JD, MD, Ph.D, Ed.D, etc.)": "Tiến sĩ / Chuyên sâu",
    "Associate degree (A.A., A.S., etc.)": "Cao đẳng (Associate)",
    "Primary/elementary school": "Tiểu học",
    "Something else": "Khác",
}
ed_counts = df_raw["EdLevel"].map(ed_map).dropna().value_counts()
sns.barplot(
    x=ed_counts.values,
    y=ed_counts.index,
    hue=ed_counts.index,
    palette="Purples_r",
    legend=False,
    ax=axes2[1, 1],
)
axes2[1, 1].set_title("4. Phân bố trình độ học vấn gốc (EdLevel)", fontweight="bold")
axes2[1, 1].set_xlabel("Số lượng bản ghi")
axes2[1, 1].set_ylabel("")

plt.tight_layout()
plt.savefig("./src/reports/intro_4plots_overview.png", dpi=300, bbox_inches="tight")
plt.show()

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

# Đọc dữ liệu gốc (chỉ load 2 cột cần vẽ cho nhẹ RAM)
df_raw = pd.read_csv(
    "./src/datasets/results.csv",
    usecols=["MainBranch", "Country"],
    low_memory=False,
)

sns.set_theme(style="whitegrid", font_scale=1.1)

# ==============================================================================
# 1. BIỂU ĐỒ MAINBRANCH (Đối tượng khảo sát)
# ==============================================================================
short_labels = {
    "I am a developer by profession": "Developer chuyên nghiệp",
    "I am not primarily a developer, but I write code sometimes as part of my work/studies": "Viết code hỗ trợ công việc/học tập",
    "I am learning to code": "Đang học lập trình",
    "I code primarily as a hobby": "Lập trình vì sở thích",
    "I used to be a developer by profession, but no longer am": "Từng là Developer (đã nghỉ)",
    "Prefer not to say": "Không muốn tiết lộ",
}
mb_counts = df_raw["MainBranch"].map(short_labels).fillna("Khác").value_counts()

plt.figure(figsize=(8, 4.2))
ax1 = sns.barplot(
    x=mb_counts.values,
    y=mb_counts.index,
    hue=mb_counts.index,
    palette="Blues_r",
    legend=False,
)
for i, v in enumerate(mb_counts.values):
    ax1.text(
        v + 300, i, f"{v:,} ({v / len(df_raw) * 100:.1f}%)", va="center", fontsize=10
    )
plt.xlim(0, mb_counts.max() * 1.25)
plt.title("Phân bố đối tượng tham gia khảo sát (MainBranch)", fontweight="bold")
plt.xlabel("Số lượng bản ghi")
plt.ylabel("")
plt.tight_layout()
plt.savefig("./src/reports/raw_mainbranch.png", dpi=300, bbox_inches="tight")
plt.show()

# ==============================================================================
# 2. BIỂU ĐỒ TOP 10 QUỐC GIA (Country)
# ==============================================================================
country_clean = df_raw["Country"].replace(
    {
        "United States of America": "USA",
        "United Kingdom of Great Britain and Northern Ireland": "UK",
    }
)
top_countries = country_clean.value_counts().head(10)

plt.figure(figsize=(8, 4.2))
ax2 = sns.barplot(
    x=top_countries.values,
    y=top_countries.index,
    hue=top_countries.index,
    palette="BuGn_r",
    legend=False,
)
for i, v in enumerate(top_countries.values):
    ax2.text(v + 120, i, f"{v:,}", va="center", fontsize=10)
plt.xlim(0, top_countries.max() * 1.15)
plt.title("Top 10 quốc gia có số lượng phản hồi cao nhất", fontweight="bold")
plt.xlabel("Số lượng bản ghi")
plt.ylabel("")
plt.tight_layout()
plt.savefig("./src/reports/raw_top_countries.png", dpi=300, bbox_inches="tight")
plt.show()

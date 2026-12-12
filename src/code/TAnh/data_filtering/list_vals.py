import json

import pandas as pd

df = pd.read_csv("./src/datasets/filtered_data.csv", low_memory=False)
total_rows = len(df)

result = {}

for col in df.columns:
    value_counts = df[col].value_counts(dropna=True)

    col_stats = {str(k): int(v) for k, v in value_counts.items()}

    na_count = df[col].isna().sum()
    na_percent = round((na_count / total_rows) * 100, 2) if total_rows > 0 else 0.0
    col_stats["na_percentage"] = na_percent

    result[col] = col_stats

output_path = "./src/datasets/filtered_data_summary.json"
with open(output_path, "w", encoding="utf-8") as f:
    json.dump(result, f, ensure_ascii=False, indent=4)

print(f"Đã lưu thống kê vào: {output_path}")

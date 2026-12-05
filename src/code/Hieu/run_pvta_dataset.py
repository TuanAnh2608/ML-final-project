import json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)
from sklearn.preprocessing import StandardScaler

# 1. Cấu hình đường dẫn (sửa lại nếu bạn giải nén vào thư mục khác)
DATA_DIR = Path("src/datasets/pvta_7030")
OUT_DIR = Path("outputs/pvta_7030_softmax")
OUT_DIR.mkdir(parents=True, exist_ok=True)

# 2. Đọc dữ liệu train/test 70:30
# Nếu dùng bộ đã scale sẵn: X_train70_scaled.csv & X_test30_scaled.csv
# Nếu dùng bộ chưa scale: X_train70.csv & X_test30.csv (bật USE_PRE_SCALED = False)
USE_PRE_SCALED = True

if USE_PRE_SCALED:
    X_train = pd.read_csv(DATA_DIR / "X_train70_scaled.csv")
    X_test = pd.read_csv(DATA_DIR / "X_test30_scaled.csv")
else:
    X_train_raw = pd.read_csv(DATA_DIR / "X_train70.csv")
    X_test_raw = pd.read_csv(DATA_DIR / "X_test30.csv")
    scaler = StandardScaler()
    X_train = pd.DataFrame(
        scaler.fit_transform(X_train_raw), columns=X_train_raw.columns
    )
    X_test = pd.DataFrame(
        scaler.transform(X_test_raw), columns=X_test_raw.columns
    )

y_train = pd.read_csv(DATA_DIR / "y_train70.csv")["Salary_Class"].astype(int)
y_test = pd.read_csv(DATA_DIR / "y_test30.csv")["Salary_Class"].astype(int)

# 3. Huấn luyện Softmax Regression (không giảm chiều)
clf = LogisticRegression(max_iter=1000, random_state=42)
clf.fit(X_train, y_train)

# 4. Dự đoán và tính toán chỉ số đánh giá
y_train_pred = clf.predict(X_train)
y_test_pred = clf.predict(X_test)

train_acc = accuracy_score(y_train, y_train_pred)
test_acc = accuracy_score(y_test, y_test_pred)
gap = train_acc - test_acc
macro_f1 = f1_score(y_test, y_test_pred, average="macro")
weighted_f1 = f1_score(y_test, y_test_pred, average="weighted")
cm = confusion_matrix(y_test, y_test_pred)
target_names = ["Thap", "Trung binh", "Cao"]
report_dict = classification_report(
    y_test, y_test_pred, target_names=target_names, output_dict=True, digits=4
)
report_text = classification_report(
    y_test, y_test_pred, target_names=target_names, digits=4
)

# 5. In kết quả ra màn hình
print(f"Samples     : Train={len(X_train)}, Test={len(X_test)}")
print(f"Features    : {X_train.shape[1]}")
print(f"Train Acc   : {train_acc:.4f} ({train_acc * 100:.2f}%)")
print(f"Test Acc    : {test_acc:.4f} ({test_acc * 100:.2f}%)")
print(f"Gap         : {gap:+.4f} ({gap * 100:+.2f}%)")
print(f"Macro-F1    : {macro_f1:.4f}")
print(f"Weighted-F1 : {weighted_f1:.4f}")
print("\nConfusion Matrix (rows=Actual, cols=Predicted):")
print(cm)
print("\nClassification Report:")
print(report_text)

# 6. Lưu kết quả ra CSV và JSON
summary_df = pd.DataFrame([{
    "Kich_ban": "70:30_PVTA_no_dim_red",
    "Train_Mau": len(X_train),
    "Test_Mau": len(X_test),
    "So_dac_trung": X_train.shape[1],
    "Train_Accuracy": round(float(train_acc), 4),
    "Test_Accuracy": round(float(test_acc), 4),
    "Chenh_lech_Acc": round(float(gap), 4),
    "Macro_F1": round(float(macro_f1), 4),
    "Weighted_F1": round(float(weighted_f1), 4),
    "F1_Thap": round(float(report_dict["Thap"]["f1-score"]), 4),
    "F1_Trung_binh": round(float(report_dict["Trung binh"]["f1-score"]), 4),
    "F1_Cao": round(float(report_dict["Cao"]["f1-score"]), 4),
}])
summary_df.to_csv(OUT_DIR / "pvta_7030_softmax_summary.csv", index=False)

details_payload = {
    "70:30_PVTA_no_dim_red": {
        "n_features": int(X_train.shape[1]),
        "train_accuracy": float(train_acc),
        "test_accuracy": float(test_acc),
        "gap": float(gap),
        "macro_f1": float(macro_f1),
        "weighted_f1": float(weighted_f1),
        "confusion_matrix": cm.tolist(),
        "classification_report": report_dict,
        "classification_report_text": report_text,
    }
}
with open(OUT_DIR / "pvta_7030_softmax_report.json", "w", encoding="utf-8") as f:
    json.dump(details_payload, f, indent=2, ensure_ascii=False)

print(f"\nSaved results to: {OUT_DIR}")
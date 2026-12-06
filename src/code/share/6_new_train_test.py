"""
Bước 6: Chia tập Train/Test (70/30, 60/40, 80/20), tạo nhãn Salary_Class chống rò rỉ dữ liệu,
điền giá trị thiếu (Median/Mode) theo tập Train và đồng bộ cột One-Hot.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

# ==============================================================================
# CẤU HÌNH ĐƯỜNG DẪN & THAM SỐ
# ==============================================================================
TEST_SIZE = 0.4  # Đổi giá trị ở đây
INPUT_PATH = Path("./src/datasets/processed_data.csv")
CONFIG_PATH = Path("./src/datasets/encoding_config.json")
OUTPUT_DIR = Path(f"./src/datasets/{int(100 - TEST_SIZE * 100)}{int(TEST_SIZE * 100)}")
RANDOM_STATE = 42


def main() -> None:
    df = pd.read_csv(INPUT_PATH)

    # Kiểm tra đồng bộ cột với file cấu hình bước 5 (nếu có)
    if CONFIG_PATH.exists():
        config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        assert df.columns.tolist() == config["processed_columns"], (
            "Danh sách cột của processed_data.csv không khớp với encoding_config.json!"
        )

    # ==========================================================================
    # 1. CHIA TẬP TRAIN / TEST TRƯỚC KHI TẠO NHÃN & ĐIỀN KHUYẾT
    # ==========================================================================
    X = df.drop(columns=["ConvertedCompYearly"])
    y_raw = df["ConvertedCompYearly"]

    # Dùng phân vị tạm thời chỉ để chia tầng (stratify) cân bằng phân phối lương
    temp_stratify = pd.qcut(y_raw, q=3, labels=False)

    X_train, X_test, y_train_raw, y_test_raw = train_test_split(
        X,
        y_raw,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE,
        stratify=temp_stratify,
    )
    X_train = X_train.copy()
    X_test = X_test.copy()

    # ==========================================================================
    # 2. TẠO NHÃN SALARY_CLASS (CHỈ HỌC NGƯỠNG TERTILE TRÊN y_train)
    # ==========================================================================
    y_train, train_bins = pd.qcut(
        y_train_raw,
        q=3,
        labels=[0, 1, 2],  # 0: Low, 1: Medium, 2: High
        retbins=True,
    )
    y_train = y_train.astype(int).rename("Salary_Class")

    # Dùng ngưỡng [-inf, q33, q66, +inf] của Train để gán nhãn cho Test
    # (tránh sinh NaN nếu tập Test có giá trị lương nhỏ hơn min hoặc lớn hơn max của Train)
    test_bins = [-np.inf, float(train_bins[1]), float(train_bins[2]), np.inf]
    y_test = (
        pd.cut(
            y_test_raw,
            bins=test_bins,
            labels=[0, 1, 2],
            include_lowest=True,
        )
        .astype(int)
        .rename("Salary_Class")
    )

    print(
        f"Ngưỡng chia tertile học từ Train (USD/năm): "
        f"Low <= {train_bins[1]:,.0f} | Medium <= {train_bins[2]:,.0f} | High > {train_bins[2]:,.0f}"
    )
    print("Phân bố nhãn y_train:\n", y_train.value_counts().sort_index().to_dict())
    print("Phân bố nhãn y_test :\n", y_test.value_counts().sort_index().to_dict())

    # ==========================================================================
    # 3. ĐIỀN GIÁ TRỊ THIẾU (NaN) - CHỈ TÍNH THỐNG KÊ TRÊN X_train
    # ==========================================================================
    # 3.1. YearsCode: điền median theo nhóm Age tính trên X_train
    age_yearscode_med = X_train.groupby("Age")["YearsCode"].median()
    global_yearscode_med = float(X_train["YearsCode"].median())

    X_train["YearsCode"] = (
        X_train["YearsCode"]
        .fillna(X_train["Age"].map(age_yearscode_med))
        .fillna(global_yearscode_med)
    )
    X_test["YearsCode"] = (
        X_test["YearsCode"]
        .fillna(X_test["Age"].map(age_yearscode_med))
        .fillna(global_yearscode_med)
    )

    # 3.2. Các cột số & thứ bậc: điền median tính trên X_train
    median_cols = ["EdLevel", "OrgSize", "ToolCountWork", "AISelect"]
    fitted_medians: dict[str, float] = {}
    for col in median_cols:
        med_val = float(X_train[col].median())
        fitted_medians[col] = med_val
        X_train[col] = X_train[col].fillna(med_val)
        X_test[col] = X_test[col].fillna(med_val)

    # 3.3. Các cột nhị phân / phân loại: điền mode tính trên X_train
    mode_cols = ["ICorPM", "PurchaseInfluence", "RemoteWork"]
    fitted_modes: dict[str, object] = {}
    for col in mode_cols:
        mode_val = X_train[col].mode()[0]
        fitted_modes[col] = (
            mode_val.item() if isinstance(mode_val, np.generic) else mode_val
        )
        X_train[col] = X_train[col].fillna(mode_val)
        X_test[col] = X_test[col].fillna(mode_val)

    # ==========================================================================
    # 4. ONE-HOT CỘT RemoteWork & ĐỒNG BỘ CỘT X_test THEO X_train
    # ==========================================================================
    X_train = pd.get_dummies(X_train, columns=["RemoteWork"], dtype=int)
    X_test = pd.get_dummies(X_test, columns=["RemoteWork"], dtype=int)
    X_test = X_test.reindex(columns=X_train.columns, fill_value=0)

    # ==========================================================================
    # 5. KIỂM TRA TOÀN VẸN DỮ LIỆU
    # ==========================================================================
    assert X_train.isna().sum().sum() == 0, "X_train vẫn còn giá trị NaN!"
    assert X_test.isna().sum().sum() == 0, "X_test vẫn còn giá trị NaN!"
    assert y_train.isna().sum() == 0, "y_train có giá trị NaN!"
    assert y_test.isna().sum() == 0, "y_test có giá trị NaN!"
    assert list(X_train.columns) == list(X_test.columns), (
        "Cột X_train và X_test bị lệch!"
    )
    assert X_train.select_dtypes(exclude="number").shape[1] == 0, (
        f"X_train vẫn còn cột không phải dạng số: {X_train.select_dtypes(exclude='number').columns.tolist()}"
    )

    # ==========================================================================
    # 6. LƯU TẬP TRAIN/TEST & THAM SỐ HỌC TỪ TRAIN
    # ==========================================================================
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    X_train.to_csv(OUTPUT_DIR / f"X_train{int(100 - TEST_SIZE * 100)}.csv", index=False)
    X_test.to_csv(OUTPUT_DIR / f"X_test{int(TEST_SIZE * 100)}.csv", index=False)
    y_train.to_csv(OUTPUT_DIR / f"y_train{int(100 - TEST_SIZE * 100)}.csv", index=False)
    y_test.to_csv(OUTPUT_DIR / f"y_test{int(TEST_SIZE * 100)}.csv", index=False)

    split_artifacts = {
        "test_size": TEST_SIZE,
        "random_state": RANDOM_STATE,
        "salary_tertile_bins_usd": [float(b) for b in train_bins],
        "years_code_median_by_age": {
            str(int(k)): float(v) for k, v in age_yearscode_med.items()
        },
        "years_code_global_median": global_yearscode_med,
        "fitted_medians": fitted_medians,
        "fitted_modes": fitted_modes,
        "final_feature_columns": X_train.columns.tolist(),
    }
    (OUTPUT_DIR / "split_artifacts.json").write_text(
        json.dumps(split_artifacts, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    print("\nHoàn tất chuẩn bị dữ liệu sạch:")
    print(f"- X_train: {X_train.shape} | y_train: {y_train.shape}")
    print(f"- X_test : {X_test.shape} | y_test : {y_test.shape}")
    print(f"- Đã lưu tham số chống rò rỉ tại: {OUTPUT_DIR / 'split_artifacts.json'}")


if __name__ == "__main__":
    main()

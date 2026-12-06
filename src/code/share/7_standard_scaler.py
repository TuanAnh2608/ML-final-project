"""
Chuẩn hóa dữ liệu (StandardScaler) cho cả 3 tỷ lệ chia Train/Test (80/20, 70/30, 60/40)
và lưu thành các file CSV mới để phục vụ huấn luyện mô hình trên dữ liệu gốc.
"""

from pathlib import Path

import pandas as pd
from sklearn.preprocessing import StandardScaler

BASE_DIR = Path("./src/datasets")
RATIOS = ["80", "70", "60"]


def main() -> None:
    for train_r in RATIOS:
        test_r = str(100 - int(train_r))
        folder = BASE_DIR / f"{train_r}{test_r}"

        x_train_path = folder / f"X_train{train_r}.csv"
        x_test_path = folder / f"X_test{test_r}.csv"

        if not x_train_path.exists() or not x_test_path.exists():
            print(f"[Bỏ qua] Không tìm thấy dữ liệu trong thư mục {folder}")
            continue

        X_train = pd.read_csv(x_train_path)
        X_test = pd.read_csv(x_test_path)
        cols = X_train.columns.tolist()

        # Fit trên Train, Transform sang Test để tránh rò rỉ dữ liệu
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)

        # Lưu giữ lại tên cột gốc và xuất ra file CSV
        out_train = folder / f"X_train{train_r}_scaled.csv"
        out_test = folder / f"X_test{test_r}_scaled.csv"

        pd.DataFrame(X_train_scaled, columns=cols).to_csv(out_train, index=False)
        pd.DataFrame(X_test_scaled, columns=cols).to_csv(out_test, index=False)

        print(f"Đã chuẩn hóa xong tỷ lệ {train_r}/{test_r}:")
        print(f"  -> {out_train} {X_train_scaled.shape}")
        print(f"  -> {out_test} {X_test_scaled.shape}")


if __name__ == "__main__":
    main()

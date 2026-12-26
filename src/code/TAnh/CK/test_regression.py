from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

# Đường dẫn thư mục dữ liệu của bạn (chỉnh lại cho khớp máy bạn)
RATIO_DIR = Path("src/datasets/v2_7030")


def evaluate_regression(y_true, y_pred, name=""):
    """Đánh giá mô hình trên thang log và thang lương gốc ($)."""
    # 1. Thang log (np.log1p)
    rmse_log = np.sqrt(mean_squared_error(y_true, y_pred))
    mae_log = mean_absolute_error(y_true, y_pred)
    r2_log = r2_score(y_true, y_pred)

    # 2. Chuyển ngược về thang USD thực tế (expm1)
    y_true_usd = np.expm1(y_true)
    y_pred_usd = np.expm1(
        np.clip(y_pred, a_min=None, a_max=15)
    )  # tránh tràn số nếu dự đoán quá lớn
    mae_usd = mean_absolute_error(y_true_usd, y_pred_usd)
    rmse_usd = np.sqrt(mean_squared_error(y_true_usd, y_pred_usd))

    print(f"=== {name} ===")
    print(
        f"  [Log-scale]  R2: {r2_log:.4f} | RMSE: {rmse_log:.4f} | MAE: {mae_log:.4f}"
    )
    print(f"  [USD-scale]  RMSE: ${rmse_usd:,.2f} | MAE: ${mae_usd:,.2f}\n")


def main():
    # 1. Đọc đặc trưng đã scale
    X_train_scaled = pd.read_csv(RATIO_DIR / "X_train_70_scaled.csv")
    X_test_scaled = pd.read_csv(RATIO_DIR / "X_test_30_scaled.csv")

    # 2. Đọc nhãn lương liên tục (ConvertedCompYearly)
    # Thay tên file cho khớp với file bạn lưu cột lương gốc
    y_train_raw = pd.read_csv(RATIO_DIR / "y_train_70_regression.csv").values.ravel()
    y_test_raw = pd.read_csv(RATIO_DIR / "y_test_30_regression.csv").values.ravel()

    # Áp dụng log1p để giảm lệch phải của dữ liệu lương
    y_train_log = np.log1p(y_train_raw)
    y_test_log = np.log1p(y_test_raw)

    # ---------------------------------------------------------
    # A. CHẠY TRÊN DỮ LIỆU GỐC (FULL FEATURES)
    # ---------------------------------------------------------
    # Linear Regression thường (dùng Ridge nếu bị đa cộng tuyến nặng sau One-Hot)
    lr_full = LinearRegression()
    lr_full.fit(X_train_scaled, y_train_log)
    y_pred_full = lr_full.predict(X_test_scaled)
    evaluate_regression(
        y_test_log, y_pred_full, name="Linear Regression (Full Features)"
    )

    # (Tùy chọn) Thử Ridge để xem có cải thiện ổn định không
    ridge_full = Ridge(alpha=1.0)
    ridge_full.fit(X_train_scaled, y_train_log)
    y_pred_ridge = ridge_full.predict(X_test_scaled)
    evaluate_regression(
        y_test_log, y_pred_ridge, name="Ridge Regression alpha=1.0 (Full Features)"
    )

    # ---------------------------------------------------------
    # B. CHẠY TRÊN DỮ LIỆU GIẢM CHIỀU (1/3 SỐ CHIỀU BẰNG PCA)
    # ---------------------------------------------------------
    n_components = max(1, X_train_scaled.shape[1] // 3)
    pca = PCA(n_components=n_components, random_state=42)
    X_train_pca = pca.fit_transform(X_train_scaled)
    X_test_pca = pca.transform(X_test_scaled)

    lr_pca = LinearRegression()
    lr_pca.fit(X_train_pca, y_train_log)
    y_pred_pca = lr_pca.predict(X_test_pca)
    evaluate_regression(
        y_test_log,
        y_pred_pca,
        name=f"Linear Regression (PCA: {n_components}/{X_train_scaled.shape[1]} features)",
    )


if __name__ == "__main__":
    main()

import json
import os

import pandas as pd
from sklearn.decomposition import PCA
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis as LDA

ratios = ["80", "70", "60"]
base_dir = os.path.join(".", "src", "datasets")
pca_summary = {}

for r in ratios:
    test_r = str(100 - int(r))
    folder = os.path.join(base_dir, f"{r}{test_r}")

    X_train = pd.read_csv(os.path.join(folder, f"X_train{r}_scaled.csv"))
    y_train = pd.read_csv(os.path.join(folder, f"y_train{r}.csv")).values.ravel()
    X_test = pd.read_csv(os.path.join(folder, f"X_test{test_r}_scaled.csv"))

    # 1. Chuẩn hóa (Fit trên Train, Transform trên Test)
    # scaler = StandardScaler()
    # X_train_scaled = scaler.fit_transform(X_train)
    # X_test_scaled = scaler.transform(X_test)

    # 2. Giảm chiều bằng PCA (giữ 95% phương sai)
    pca = PCA(n_components=0.95, random_state=42)
    X_train_pca = pca.fit_transform(X_train)
    X_test_pca = pca.transform(X_test)

    pca_cols = [f"PC{i + 1}" for i in range(X_train_pca.shape[1])]
    pd.DataFrame(X_train_pca, columns=pca_cols).to_csv(
        os.path.join(folder, f"X_train{r}_pca.csv"), index=False
    )
    pd.DataFrame(X_test_pca, columns=pca_cols).to_csv(
        os.path.join(folder, f"X_test{test_r}_pca.csv"), index=False
    )

    # Lưu thông số phương sai để vẽ biểu đồ báo cáo
    pca_summary[f"{r}/{test_r}"] = {
        "original_features": X_train.shape[1],
        "pca_components": int(pca.n_components_),
        "explained_variance_ratio": pca.explained_variance_ratio_.tolist(),
        "total_variance_retained": float(pca.explained_variance_ratio_.sum()),
    }

    # 3. Giảm chiều bằng LDA (Có giám sát - truyền thêm y_train)
    lda = LDA()
    X_train_lda = lda.fit_transform(X_train, y_train)
    X_test_lda = lda.transform(X_test)

    lda_cols = [f"LD{i + 1}" for i in range(X_train_lda.shape[1])]
    pd.DataFrame(X_train_lda, columns=lda_cols).to_csv(
        os.path.join(folder, f"X_train{r}_lda.csv"), index=False
    )
    pd.DataFrame(X_test_lda, columns=lda_cols).to_csv(
        os.path.join(folder, f"X_test{test_r}_lda.csv"), index=False
    )

# Xuất file thống kê PCA phục vụ phân tích
with open(os.path.join(base_dir, "pca_variance_report.json"), "w") as f:
    json.dump(pca_summary, f, indent=4)

print("Hoàn tất giảm chiều PCA & LDA cho cả 3 tỷ lệ!")

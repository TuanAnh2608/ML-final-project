import pandas as pd

df1 = pd.read_csv("./src/datasets/v2_6040/X_train_60.csv")
df2 = pd.read_csv("./src/datasets/v2_6040/X_test_40.csv")
print(df1.shape[0] + df2.shape[0])

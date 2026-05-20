import pandas as pd
import matplotlib.pyplot as plt
import math
import os

def plot_features_vs_time(features_file, output_dir=None):
    # 讀取 CSV
    df = pd.read_csv(features_file)

    if "Time(s)" not in df.columns:
        raise ValueError("CSV 檔缺少 'Time(s)' 欄位！請確認檔案格式。")

    # 把 Time(s) 當作 X 軸
    time_values = df["Time(s)"]

    # 取得除了 Time(s) 之外的所有特徵欄位
    feature_columns = [col for col in df.columns if col != "Time(s)"]

    # 計算子圖排列
    num_features = len(feature_columns)
    cols = 4  # 每列放 4 張圖
    rows = math.ceil(num_features / cols)

    fig, axes = plt.subplots(rows, cols, figsize=(20, rows * 3))
    axes = axes.flatten()

    # 畫每一個特徵
    for idx, feature in enumerate(feature_columns):
        axes[idx].plot(time_values, df[feature], marker='o', markersize=2, linewidth=1)
        axes[idx].set_title(feature, fontsize=10)
        axes[idx].set_xlim(min(time_values)-100, max(time_values)+100)  # 對齊時間範圍
        axes[idx].set_xlabel("Time (s)")
        axes[idx].set_ylabel(feature)

    # 移除多餘子圖
    for i in range(num_features, len(axes)):
        fig.delaxes(axes[i])

    plt.tight_layout()

    # 儲存或顯示
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)
        save_path = os.path.join(output_dir, "features_vs_time.png")
        plt.savefig(save_path, dpi=300)
        print(f"✅ 圖片已儲存到: {save_path}")
    else:
        plt.show()

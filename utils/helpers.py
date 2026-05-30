"""工具函数：时间特征生成、节假日判断、数据持久化。"""

from pathlib import Path
from datetime import datetime, date
import pandas as pd
import numpy as np

# 简易节假日列表（2026 年主要法定节假日）
HOLIDAYS_2026 = {
    date(2026, 1, 1),   # 元旦
    date(2026, 2, 17),  # 春节
    date(2026, 2, 18),  # 春节
    date(2026, 2, 19),  # 春节
    date(2026, 4, 5),   # 清明节
    date(2026, 5, 1),   # 劳动节
    date(2026, 5, 2),   # 劳动节
    date(2026, 5, 3),   # 劳动节
    date(2026, 6, 19),  # 端午节
    date(2026, 10, 1),  # 国庆节
    date(2026, 10, 2),  # 国庆节
    date(2026, 10, 3),  # 国庆节
    date(2026, 10, 4),  # 国庆节
    date(2026, 10, 5),  # 国庆节
    date(2026, 10, 6),  # 国庆节
    date(2026, 10, 7),  # 国庆节
}


def is_holiday(dt: datetime) -> bool:
    """判断给定日期是否为法定节假日。"""
    return dt.date() in HOLIDAYS_2026


def add_time_features(df: pd.DataFrame, col: str = "timestamp") -> pd.DataFrame:
    """为 DataFrame 添加时间特征列（hour, day_of_week, is_weekend, is_holiday, 季节）。"""
    ts = df[col]
    df["hour"] = ts.dt.hour
    df["day_of_week"] = ts.dt.dayofweek  # 0=周一
    df["is_weekend"] = (ts.dt.dayofweek >= 5).astype(int)
    df["is_holiday"] = ts.map(is_holiday).astype(int)

    # 季节: 3-5春, 6-8夏, 9-11秋, 12-2冬
    month = ts.dt.month
    df["season"] = month.map(
        lambda m: 0 if m in (3, 4, 5) else (1 if m in (6, 7, 8) else (2 if m in (9, 10, 11) else 3))
    )
    return df


def save_dataframe(df: pd.DataFrame, filename: str, directory: Path) -> str:
    """保存 DataFrame 到 CSV 文件。"""
    filepath = directory / filename
    df.to_csv(filepath, index=False, encoding="utf-8")
    return str(filepath)


def load_dataframe(filepath: str) -> pd.DataFrame:
    """从 CSV 加载 DataFrame。"""
    return pd.read_csv(filepath, parse_dates=["timestamp"])


def cosine_diurnal(t: np.ndarray) -> np.ndarray:
    """生成日周期模式：早晚双峰。

    峰值在 8:00 和 20:00 附近，谷值在 2:00-4:00。
    t: 0~24 的小时值数组。
    """
    morning_peak = np.exp(-((t - 8) ** 2) / 8)
    evening_peak = np.exp(-((t - 20) ** 2) / 8)
    return 0.6 * morning_peak + 0.4 * evening_peak

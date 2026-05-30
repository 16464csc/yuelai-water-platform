"""异常检测模块。

提供多种异常检测方法：
- 统计阈值法（3σ 原则、IQR）
- 滑动窗口检测
- 孤立森林
"""

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest


def detect_by_3sigma(series: pd.Series, n_sigma: float = 3) -> pd.DataFrame:
    """基于 3σ 原则检测异常值。"""
    mean = series.mean()
    std = series.std()
    upper = mean + n_sigma * std
    lower = mean - n_sigma * std

    result = pd.DataFrame({
        "value": series,
        "lower_bound": lower,
        "upper_bound": upper,
        "is_anomaly": (series > upper) | (series < lower),
    })
    result["anomaly_type"] = result.apply(
        lambda r: "偏高" if r["is_anomaly"] and r["value"] > r["upper_bound"]
        else ("偏低" if r["is_anomaly"] and r["value"] < r["lower_bound"]
              else "正常"),
        axis=1,
    )
    return result


def detect_by_iqr(series: pd.Series, multiplier: float = 1.5) -> pd.DataFrame:
    """基于 IQR 四分位距法检测异常值。"""
    q1 = series.quantile(0.25)
    q3 = series.quantile(0.75)
    iqr = q3 - q1
    lower = q1 - multiplier * iqr
    upper = q3 + multiplier * iqr

    result = pd.DataFrame({
        "value": series,
        "lower_bound": lower,
        "upper_bound": upper,
        "is_anomaly": (series > upper) | (series < lower),
    })
    result["anomaly_type"] = result.apply(
        lambda r: "偏高" if r["is_anomaly"] and r["value"] > r["upper_bound"]
        else ("偏低" if r["is_anomaly"] and r["value"] < r["lower_bound"]
              else "正常"),
        axis=1,
    )
    return result


def detect_by_sliding_window(series: pd.Series,
                             window: int = 24,
                             n_sigma: float = 3) -> pd.DataFrame:
    """基于滑动窗口的异常检测。"""
    rolling_mean = series.rolling(window=window, center=True).mean()
    rolling_std = series.rolling(window=window, center=True).std()

    upper = rolling_mean + n_sigma * rolling_std
    lower = rolling_mean - n_sigma * rolling_std

    result = pd.DataFrame({
        "value": series,
        "rolling_mean": rolling_mean,
        "lower_bound": lower,
        "upper_bound": upper,
        "is_anomaly": (series > upper) | (series < lower),
    })
    # 窗口边缘的 NaN 视为正常
    result["is_anomaly"] = result["is_anomaly"].fillna(False)
    return result


def detect_isolation_forest(series: pd.Series,
                            contamination: float = 0.05,
                            random_state: int = 42) -> pd.DataFrame:
    """基于孤立森林的异常检测。"""
    values = series.values.reshape(-1, 1)
    model = IsolationForest(
        contamination=contamination,
        random_state=random_state,
        n_estimators=100,
    )
    preds = model.fit_predict(values)
    scores = model.score_samples(values)

    result = pd.DataFrame({
        "value": series,
        "anomaly_score": scores,
        "is_anomaly": preds == -1,
    })
    return result


def multi_method_detection(series: pd.Series) -> pd.DataFrame:
    """综合多种方法进行异常检测（多数投票）。"""
    sigma_result = detect_by_3sigma(series)
    iqr_result = detect_by_iqr(series)
    iforest_result = detect_isolation_forest(series)

    votes = pd.DataFrame({
        "3sigma": sigma_result["is_anomaly"].astype(int),
        "iqr": iqr_result["is_anomaly"].astype(int),
        "isolation_forest": iforest_result["is_anomaly"].astype(int),
    })
    result = pd.DataFrame({
        "value": series.values,
        "anomaly_score_3sigma": sigma_result["anomaly_type"],
        "anomaly_score_iqr": iqr_result["anomaly_type"],
        "anomaly_score_iforest": iforest_result["anomaly_score"],
        "vote_count": votes.sum(axis=1),
        "is_anomaly": votes.sum(axis=1) >= 2,  # 至少 2 种方法认定
    })
    return result


def anomaly_report(df: pd.DataFrame,
                   value_col: str = "water_demand",
                   timestamp_col: str = "timestamp",
                   group_col: str = "community_id") -> pd.DataFrame:
    """生成全量数据的异常检测报告。

    Args:
        df: 输入 DataFrame
        value_col: 数值列名
        timestamp_col: 时间列名
        group_col: 分组列名

    Returns:
        标记异常的结果 DataFrame
    """
    result = df[[timestamp_col, group_col, value_col]].copy()
    result = result.sort_values(timestamp_col)

    detection = multi_method_detection(result[value_col])
    result["is_anomaly"] = detection["is_anomaly"]
    result["vote_count"] = detection["vote_count"]

    # 异常严重等级
    mean_v = result[value_col].mean()
    std_v = result[value_col].std()
    result["deviation"] = (result[value_col] - mean_v) / std_v
    result["severity"] = result["deviation"].abs().apply(
        lambda x: "严重" if x > 5 else ("中等" if x > 3 else ("轻微" if x > 2 else "正常"))
    )
    return result

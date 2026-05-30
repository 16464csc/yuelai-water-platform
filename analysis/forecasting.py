"""用水量预测模块。

基于 ARIMA 模型进行短期用水量预测。
- ARIMA 自动定阶或手动指定
- 预测未来 24~72 小时
- 置信区间输出
- 评估指标：MAE, RMSE, MAPE
"""

import warnings
import numpy as np
import pandas as pd
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tsa.stattools import adfuller
from sklearn.metrics import mean_absolute_error, mean_squared_error

warnings.filterwarnings("ignore")


def check_stationarity(series: pd.Series) -> dict:
    """ADF 单位根检验。"""
    result = adfuller(series.dropna())
    return {
        "adf_statistic": result[0],
        "p_value": result[1],
        "is_stationary": result[1] < 0.05,
    }


def determine_d(series: pd.Series, max_d: int = 2) -> int:
    """自动确定差分阶数 d。"""
    s = series.dropna().copy()
    for d in range(max_d + 1):
        stat = check_stationarity(s)
        if stat["is_stationary"]:
            return d
        s = s.diff().dropna()
    return max_d


def train_test_split(series: pd.Series,
                     test_hours: int = 24,
                     freq_minutes: int = 60) -> tuple:
    """按时间顺序分割训练集和测试集。"""
    test_size = test_hours * (60 // freq_minutes)
    if test_size >= len(series):
        test_size = max(1, len(series) // 5)
    train = series.iloc[:-test_size]
    test = series.iloc[-test_size:]
    return train, test


def forecast_arima(
    df: pd.DataFrame,
    value_col: str = "water_demand",
    group_col: str = None,
    group_value: str = None,
    forecast_hours: int = 24,
    order: tuple = None,
    freq: str = "h",
) -> dict:
    """基于 ARIMA 的用水量预测。

    Args:
        df: 输入 DataFrame
        value_col: 预测目标列
        group_col: 分组列（可选，如 community_id）
        group_value: 分组值
        forecast_hours: 预测未来小时数
        order: ARIMA 阶数 (p,d,q)，None 则自动定阶
        freq: 重采样频率 ('h'=小时, '30min'=30分钟)

    Returns:
        包含预测结果、评估指标、模型信息的字典
    """
    # 数据过滤与重采样
    data = df.copy()
    if group_col and group_value:
        data = data[data[group_col] == group_value]

    series = (
        data.set_index("timestamp")[value_col]
        .resample(freq)
        .mean()
        .fillna(method="ffill")
    )

    if len(series) < 6:
        raise ValueError(
            f"重采样后数据点不足 (仅 {len(series)} 个)，无法训练 ARIMA 模型。"
            "需要至少 6 个数据点。"
        )

    # 分割训练/测试
    train, test = train_test_split(series, test_hours=forecast_hours)
    if len(test) < 1:
        test = train.iloc[-max(1, len(train)//10):]
        train = train.iloc[:-len(test)]

    # 确定 ARIMA 阶数
    if order is None:
        d = determine_d(train)
        order = (1, d, 1)

    # 训练 ARIMA
    model = ARIMA(train, order=order)
    fitted = model.fit()

    # 预测
    forecast_result = fitted.get_forecast(steps=len(test))
    pred_mean = forecast_result.predicted_mean
    pred_ci = forecast_result.conf_int()

    # 评估
    actual = test.values
    predicted = pred_mean.values
    mae = mean_absolute_error(actual, predicted)
    rmse = np.sqrt(mean_squared_error(actual, predicted))
    mape = np.mean(np.abs((actual - predicted) / (actual + 1e-10))) * 100

    # 未来 forecast_hours 预测
    future_forecast = fitted.get_forecast(steps=forecast_hours)
    future_mean = future_forecast.predicted_mean
    future_ci = future_forecast.conf_int()

    # 拼接历史 + 预测
    history_df = pd.DataFrame({
        "timestamp": train.index,
        "value": train.values,
        "type": "历史",
    })
    actual_df = pd.DataFrame({
        "timestamp": test.index,
        "value": actual,
        "type": "实际",
    })
    forecast_df = pd.DataFrame({
        "timestamp": test.index,
        "value": predicted,
        "type": "预测",
    })
    future_df = pd.DataFrame({
        "timestamp": future_mean.index,
        "value": future_mean.values,
        "type": "未来预测",
    })

    return {
        "history": train,
        "test": test,
        "prediction": pred_mean,
        "future_forecast": future_mean,
        "future_ci_lower": future_ci.iloc[:, 0],
        "future_ci_upper": future_ci.iloc[:, 1],
        "metrics": {
            "MAE": round(mae, 3),
            "RMSE": round(rmse, 3),
            "MAPE": round(mape, 2),
        },
        "model_order": order,
        "summary": fitted.summary(),
        "plot_data": pd.concat([history_df, actual_df, forecast_df, future_df],
                               ignore_index=True),
    }

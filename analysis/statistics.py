"""统计分析模块。

提供用水量数据的多维度聚合统计功能：
- 按时/日/周/月/季度聚合
- 统计指标：总量、均值、峰/谷值、峰/谷现时间
- 日变化系数
- 同比/环比对比
- 多区域对比
"""

import pandas as pd
import numpy as np


def aggregate_by_hour(df: pd.DataFrame,
                      value_col: str = "water_demand") -> pd.DataFrame:
    """按小时聚合：统计每小时的平均用水量。"""
    agg = df.groupby("hour")[value_col].agg(["mean", "std", "min", "max"])
    agg.columns = ["mean_demand", "std_demand", "min_demand", "max_demand"]
    agg = agg.round(2).reset_index()
    agg["hour"] = agg["hour"].astype(int)
    return agg


def aggregate_by_day(df: pd.DataFrame,
                     value_col: str = "water_demand") -> pd.DataFrame:
    """按天聚合：统计每日用水总量与峰谷。"""
    daily = df.copy()
    daily["date"] = daily["timestamp"].dt.date
    agg = daily.groupby("date")[value_col].agg(["sum", "mean", "std", "min", "max"])
    # 峰现/谷现时间
    peak_hour = daily.loc[
        daily.groupby("date")[value_col].idxmax(), ["date", "hour"]
    ].set_index("date")["hour"]
    trough_hour = daily.loc[
        daily.groupby("date")[value_col].idxmin(), ["date", "hour"]
    ].set_index("date")["hour"]

    agg["peak_hour"] = peak_hour
    agg["trough_hour"] = trough_hour
    agg.columns = [
        "total", "mean", "std", "min", "max",
        "peak_hour", "trough_hour",
    ]
    # 日变化系数 = 日最高时用水量 / 日平均时用水量
    agg["daily_variation_coeff"] = (agg["max"] / agg["mean"]).round(2)
    return agg.round(2).reset_index()


def aggregate_by_week(df: pd.DataFrame,
                      value_col: str = "water_demand") -> pd.DataFrame:
    """按周聚合。"""
    weekly = df.copy()
    weekly["week"] = weekly["timestamp"].dt.isocalendar().week.astype(int)
    weekly["year"] = weekly["timestamp"].dt.isocalendar().year.astype(int)
    agg = weekly.groupby(["year", "week"])[value_col].agg(
        ["sum", "mean", "std", "min", "max"]
    ).round(2).reset_index()
    agg.columns = ["year", "week", "total", "mean", "std", "min", "max"]
    return agg


def aggregate_by_month(df: pd.DataFrame,
                       value_col: str = "water_demand") -> pd.DataFrame:
    """按月聚合。"""
    monthly = df.copy()
    monthly["month"] = monthly["timestamp"].dt.month
    monthly["year"] = monthly["timestamp"].dt.year
    agg = monthly.groupby(["year", "month"])[value_col].agg(
        ["sum", "mean", "std", "min", "max"]
    ).round(2).reset_index()
    agg.columns = ["year", "month", "total", "mean", "std", "min", "max"]
    return agg


def compare_periods(df: pd.DataFrame,
                    period: str = "month",
                    value_col: str = "water_demand") -> pd.DataFrame:
    """同期对比：按年-月/年-周计算同比。"""
    df = df.copy()
    df["year"] = df["timestamp"].dt.year
    data = []
    if period == "month":
        df["period"] = df["timestamp"].dt.month
    elif period == "week":
        df["period"] = df["timestamp"].dt.isocalendar().week.astype(int)
    else:
        raise ValueError("period 必须是 'month' 或 'week'")

    for (year, period_val), group in df.groupby(["year", "period"]):
        data.append({
            "year": year,
            "period": period_val,
            "total": group[value_col].sum(),
            "mean": group[value_col].mean(),
        })
    result = pd.DataFrame(data).sort_values(["year", "period"]).reset_index(drop=True)

    # 计算环比（与上一期比）和同比（与去年同期比）
    result["total_growth_rate"] = result["total"].pct_change().round(4)
    result["total_yoy"] = result.groupby("period")["total"].transform(
        lambda x: x.pct_change()
    ).round(4)
    return result


def community_comparison(df: pd.DataFrame,
                         value_col: str = "water_demand") -> pd.DataFrame:
    """多小区/区域对比统计。"""
    return (
        df.groupby("community_id")[value_col]
        .agg(["mean", "std", "min", "max", "sum"])
        .round(2)
        .reset_index()
    )


def full_report(df: pd.DataFrame,
                value_col: str = "water_demand") -> dict:
    """生成完整统计分析报告。"""
    return {
        "by_hour": aggregate_by_hour(df, value_col),
        "by_day": aggregate_by_day(df, value_col),
        "by_week": aggregate_by_week(df, value_col),
        "by_month": aggregate_by_month(df, value_col),
        "community": community_comparison(df, value_col),
        "overview": {
            "total_demand": round(df[value_col].sum(), 2),
            "mean_demand": round(df[value_col].mean(), 2),
            "max_demand": round(df[value_col].max(), 2),
            "min_demand": round(df[value_col].min(), 2),
            "std_demand": round(df[value_col].std(), 2),
            "data_points": len(df),
            "date_range": f"{df['timestamp'].min()} ~ {df['timestamp'].max()}",
        },
    }

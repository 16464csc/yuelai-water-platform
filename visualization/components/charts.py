"""可复用的 Plotly 图表组件。"""

import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd


THEME = {
    "primary": "#1f77b4",
    "secondary": "#ff7f0e",
    "success": "#2ca02c",
    "danger": "#d62728",
    "warning": "#ffcc00",
    "grid": "#e8e8e8",
    "bg": "#fafafa",
}


def line_chart(
    df: pd.DataFrame,
    x: str,
    y: str,
    title: str = "",
    color: str = None,
    xlabel: str = None,
    ylabel: str = None,
    add_range: tuple = None,
) -> go.Figure:
    """基础折线图。"""
    fig = px.line(df, x=x, y=y, color=color, title=title)
    fig.update_layout(
        xaxis_title=xlabel or x,
        yaxis_title=ylabel or y,
        template="plotly_white",
        hovermode="x unified",
        margin=dict(l=40, r=40, t=40, b=40),
    )
    if add_range:
        fig.add_hrect(
            y0=add_range[0], y1=add_range[1],
            fillcolor="green", opacity=0.05,
            layer="below", line_width=0,
        )
    return fig


def dual_axis_chart(
    df: pd.DataFrame,
    x: str,
    y1: str,
    y2: str,
    title: str = "",
    y1_label: str = None,
    y2_label: str = None,
) -> go.Figure:
    """双纵轴图表。"""
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Scatter(x=df[x], y=df[y1], name=y1_label or y1,
                   line=dict(color=THEME["primary"])),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(x=df[x], y=df[y2], name=y2_label or y2,
                   line=dict(color=THEME["secondary"])),
        secondary_y=True,
    )
    fig.update_layout(title=title, template="plotly_white",
                      hovermode="x unified")
    fig.update_xaxes(title_text=x)
    fig.update_yaxes(title_text=y1_label or y1, secondary_y=False)
    fig.update_yaxes(title_text=y2_label or y2, secondary_y=True)
    return fig


def forecast_chart(
    history: pd.Series,
    actual: pd.Series,
    prediction: pd.Series,
    future: pd.Series = None,
    future_ci_lower: pd.Series = None,
    future_ci_upper: pd.Series = None,
    title: str = "用水量预测",
) -> go.Figure:
    """预测结果对比图。"""
    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=history.index, y=history.values,
        name="历史数据", line=dict(color=THEME["primary"], width=2),
    ))
    fig.add_trace(go.Scatter(
        x=actual.index, y=actual.values,
        name="实际值", line=dict(color=THEME["success"], width=2, dash="dot"),
    ))
    fig.add_trace(go.Scatter(
        x=prediction.index, y=prediction.values,
        name="预测值", line=dict(color=THEME["secondary"], width=2),
    ))

    if future is not None:
        fig.add_trace(go.Scatter(
            x=future.index, y=future.values,
            name="未来预测", line=dict(color=THEME["danger"], width=2, dash="dash"),
        ))
        if future_ci_lower is not None and future_ci_upper is not None:
            fig.add_trace(go.Scatter(
                x=list(future.index) + list(future.index[::-1]),
                y=list(future_ci_upper.values) + list(future_ci_lower.values[::-1]),
                fill="toself",
                fillcolor="rgba(214, 39, 40, 0.15)",
                line=dict(width=0),
                name="置信区间",
            ))

    fig.update_layout(
        title=title, template="plotly_white",
        hovermode="x unified",
        xaxis_title="时间", yaxis_title="用水量 (m³)",
        legend=dict(orientation="h", y=1.1),
        margin=dict(l=40, r=40, t=50, b=40),
    )
    return fig


def anomaly_scatter(
    df: pd.DataFrame,
    x: str,
    y: str,
    anomaly_col: str = "is_anomaly",
    title: str = "异常检测结果",
) -> go.Figure:
    """异常检测散点图（异常点红色高亮）。"""
    normal = df[~df[anomaly_col]]
    anomaly = df[df[anomaly_col]]

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=normal[x], y=normal[y],
        mode="markers", name="正常",
        marker=dict(color=THEME["primary"], size=4, opacity=0.6),
    ))
    fig.add_trace(go.Scatter(
        x=anomaly[x], y=anomaly[y],
        mode="markers", name="异常",
        marker=dict(color=THEME["danger"], size=8,
                    symbol="x", line=dict(width=1, color="darkred")),
    ))
    fig.update_layout(
        title=title, template="plotly_white",
        hovermode="x unified",
        margin=dict(l=40, r=40, t=40, b=40),
    )
    return fig


def bar_chart(
    df: pd.DataFrame,
    x: str,
    y: str,
    title: str = "",
    color: str = None,
) -> go.Figure:
    """柱状图。"""
    fig = px.bar(df, x=x, y=y, color=color, title=title,
                 text_auto=".1f")
    fig.update_layout(
        template="plotly_white",
        margin=dict(l=40, r=40, t=40, b=40),
    )
    return fig


def heatmap_hour_day(
    df: pd.DataFrame,
    value_col: str = "water_demand",
    title: str = "用水量热力图（小时×星期）",
) -> go.Figure:
    """小时-星期热力图。"""
    pivot = df.pivot_table(
        values=value_col,
        index="hour",
        columns="day_of_week",
        aggfunc="mean",
    )
    labels = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
    pivot.columns = labels[: len(pivot.columns)]

    fig = px.imshow(
        pivot.values,
        x=pivot.columns,
        y=pivot.index.astype(int),
        title=title,
        color_continuous_scale="Blues",
        labels={"x": "星期", "y": "小时", "color": "用水量"},
        aspect="auto",
    )
    fig.update_layout(margin=dict(l=40, r=40, t=40, b=40))
    return fig


def kpi_card(value, label: str, delta: str = None, unit: str = ""):
    """KPI 指标卡片（使用 Plotly 的指标图）。"""
    fig = go.Figure()
    fig.add_trace(go.Indicator(
        mode="number+delta" if delta else "number",
        value=value,
        number={"suffix": f" {unit}", "font": {"size": 40}},
        title={"text": label, "font": {"size": 16}},
        delta={"reference": float(delta), "valueformat": ".1f"} if delta else None,
    ))
    fig.update_layout(
        height=160,
        margin=dict(l=20, r=20, t=40, b=20),
        paper_bgcolor="white",
    )
    return fig

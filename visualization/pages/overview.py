"""概览仪表盘页面。"""

import streamlit as st
import pandas as pd
from visualization.components.charts import line_chart, kpi_card, heatmap_hour_day


def show(df_demand, df_pressure):
    st.markdown("## 实时数据概览")

    # 最新数据
    latest_demand = df_demand["water_demand"].iloc[-1]
    today_total = df_demand[df_demand["timestamp"].dt.date ==
                            df_demand["timestamp"].dt.date.max()]["water_demand"].sum()
    latest_pressure = df_pressure["pressure"].iloc[-1]
    yesterday_total = df_demand[
        df_demand["timestamp"].dt.date ==
        df_demand["timestamp"].dt.date.max() - pd.Timedelta(days=1)
    ]["water_demand"].sum() if len(df_demand) > 0 else 0

    col1, col2, col3 = st.columns(3)
    with col1:
        st.plotly_chart(
            kpi_card(round(latest_demand, 1), "当前用水量", unit="m³/h"),
            use_container_width=True,
        )
    with col2:
        delta_val = round(today_total - yesterday_total, 1) if yesterday_total > 0 else None
        st.plotly_chart(
            kpi_card(round(today_total, 1), "今日用水总量",
                     delta=str(delta_val) if delta_val else None, unit="m³"),
            use_container_width=True,
        )
    with col3:
        st.plotly_chart(
            kpi_card(round(latest_pressure, 3), "当前管网压力", unit="MPa"),
            use_container_width=True,
        )

    # 近 24 小时趋势
    st.markdown("### 近 24 小时用水量趋势")
    cutoff = pd.Timestamp.now() - pd.Timedelta(hours=24)
    recent = df_demand[df_demand["timestamp"] >= cutoff].copy()
    if recent.empty:
        recent = df_demand.tail(240)

    hourly = recent.set_index("timestamp").resample("h")["water_demand"].mean().reset_index()
    fig = line_chart(hourly, "timestamp", "water_demand",
                     title="", ylabel="用水量 (m³/h)")
    st.plotly_chart(fig, use_container_width=True)

    # 小时-星期热力图
    st.markdown("### 用水模式热力图")
    fig_heat = heatmap_hour_day(df_demand)
    st.plotly_chart(fig_heat, use_container_width=True)

    # 各小区统计
    st.markdown("### 各小区用水统计")
    community_stats = (
        df_demand.groupby("community_id")["water_demand"]
        .agg(["mean", "max", "sum"]).round(2).reset_index()
    )
    community_stats.columns = ["小区编号", "平均用水量 (m³/h)", "峰值 (m³/h)", "总用水量 (m³)"]
    st.dataframe(community_stats, use_container_width=True, hide_index=True)

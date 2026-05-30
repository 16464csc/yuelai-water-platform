"""历史趋势分析页面。"""

import streamlit as st
import pandas as pd
from visualization.components.charts import line_chart, bar_chart, dual_axis_chart
from analysis.statistics import aggregate_by_hour, aggregate_by_day, aggregate_by_month


def show(df_demand, df_weather):
    st.markdown("## 历史趋势分析")

    # 筛选条件（inline）
    with st.expander("🔍 筛选条件", expanded=False):
        col1, col2, col3, col4 = st.columns(4)
        communities = ["全部"] + sorted(df_demand["community_id"].unique().tolist())
        with col1:
            sel_community = st.selectbox("小区", communities, key="h_community")
        date_min = df_demand["timestamp"].min().date()
        date_max = df_demand["timestamp"].max().date()
        with col2:
            date_range = st.date_input("日期范围", [date_min, date_max],
                                       min_value=date_min, max_value=date_max, key="h_date")
        with col3:
            granularity = st.radio("聚合粒度", ["小时", "日", "月"],
                                   horizontal=True, key="h_gran")
        with col4:
            st.markdown("##### &nbsp;")
            if st.button("🔄 刷新数据", use_container_width=True):
                st.rerun()

    # 数据过滤
    filtered = df_demand.copy()
    if sel_community != "全部":
        filtered = filtered[filtered["community_id"] == sel_community]
    if len(date_range) == 2:
        filtered = filtered[
            (filtered["timestamp"] >= pd.Timestamp(date_range[0])) &
            (filtered["timestamp"] <= pd.Timestamp(date_range[1]) + pd.Timedelta(days=1))
        ]

    if filtered.empty:
        st.warning("所选范围内无数据")
        return

    # 趋势图
    st.markdown("### 用水量趋势")
    if granularity == "小时":
        hourly = filtered.set_index("timestamp").resample("h")["water_demand"].mean().reset_index()
        fig = line_chart(hourly, "timestamp", "water_demand",
                         "逐小时用水量趋势", ylabel="用水量 (m³/h)")
    elif granularity == "日":
        daily = aggregate_by_day(filtered)
        fig = line_chart(daily, "date", "total",
                         "每日用水总量趋势", ylabel="用水量 (m³)")
    else:
        monthly = aggregate_by_month(filtered)
        monthly["ym"] = monthly["year"].astype(str) + "-" + monthly["month"].astype(str).str.zfill(2)
        fig = bar_chart(monthly, "ym", "total", "每月用水总量")
    st.plotly_chart(fig, use_container_width=True)

    # 日周期模式
    st.markdown("### 日周期模式")
    hourly_pattern = aggregate_by_hour(filtered)
    fig_hour = bar_chart(hourly_pattern, "hour", "mean_demand",
                         "各小时平均用水量", color="hour")
    st.plotly_chart(fig_hour, use_container_width=True)

    # 叠加气温
    if df_weather is not None and not df_weather.empty:
        st.markdown("### 用水量与气温关联")
        wth = df_weather.copy()
        wth["timestamp"] = pd.to_datetime(wth["timestamp"])
        merged = pd.merge(
            filtered.set_index("timestamp").resample("h")["water_demand"].mean().reset_index(),
            wth.set_index("timestamp").resample("h")["temperature"].mean().reset_index(),
            on="timestamp", how="inner",
        )
        if not merged.empty:
            fig_dual = dual_axis_chart(
                merged, "timestamp", "water_demand", "temperature",
                y1_label="用水量 (m³/h)", y2_label="气温 (℃)",
            )
            st.plotly_chart(fig_dual, use_container_width=True)

    # 高峰期统计
    st.markdown("### 高峰期统计")
    peak_hour_data = filtered.groupby("hour")["water_demand"].mean()
    peak_hour = peak_hour_data.idxmax()
    trough_hour = peak_hour_data.idxmin()

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("用水高峰时刻", f"{int(peak_hour)}:00",
                  f"{peak_hour_data.max():.1f} m³/h")
    with col2:
        st.metric("用水低谷时刻", f"{int(trough_hour)}:00",
                  f"{peak_hour_data.min():.1f} m³/h")
    with col3:
        st.metric("日变化系数",
                  f"{peak_hour_data.max() / peak_hour_data.mean():.2f}")

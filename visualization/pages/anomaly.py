"""异常检测页面。"""

import streamlit as st
import pandas as pd
from visualization.components.charts import line_chart, anomaly_scatter, bar_chart
from analysis.anomaly_detection import anomaly_report


def show(df_demand):
    st.markdown("## 异常检测")

    with st.expander("⚙️ 检测参数", expanded=False):
        col1, col2 = st.columns(2)
        communities = ["全部"] + sorted(df_demand["community_id"].unique().tolist())
        with col1:
            sel_community = st.selectbox("检测小区", communities, key="a_community")
        with col2:
            st.markdown("##### 检测方法")
            st.markdown("综合检测 (3σ + IQR + 孤立森林 - 多数投票)")

    data = df_demand.copy()
    if sel_community != "全部":
        data = data[data["community_id"] == sel_community]
    if data.empty:
        st.warning("所选范围内无数据")
        return

    with st.spinner("正在执行异常检测..."):
        report = anomaly_report(data)

    anomalies = report[report["is_anomaly"]]

    # 概览指标
    st.markdown("### 检测概览")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("数据点数", len(report))
    with col2:
        st.metric("异常点数", len(anomalies))
    with col3:
        pct = len(anomalies) / len(report) * 100
        st.metric("异常比例", f"{pct:.2f}%")
    with col4:
        st.metric("正常率", f"{(1 - len(anomalies)/len(report))*100:.2f}%")

    # 异常散点图
    st.markdown("### 异常分布")
    fig = anomaly_scatter(report, "timestamp", "water_demand",
                          title="用水量异常分布（红色 = 异常点）")
    st.plotly_chart(fig, use_container_width=True)

    # 趋势图标注异常
    st.markdown("### 异常标注趋势图")
    hourly = data.set_index("timestamp").resample("h")["water_demand"].mean().reset_index()
    trend_fig = line_chart(hourly, "timestamp", "water_demand",
                           "用水量趋势（异常点红色标记）", ylabel="用水量 (m³/h)")
    anomaly_hours = report[report["is_anomaly"]].copy()
    if not anomaly_hours.empty:
        trend_fig.add_scatter(
            x=anomaly_hours["timestamp"], y=anomaly_hours["water_demand"],
            mode="markers", marker=dict(color="red", size=10, symbol="x"),
            name="异常点",
        )
    st.plotly_chart(trend_fig, use_container_width=True)

    # 异常详情表
    st.markdown("### 异常详情")
    if not anomalies.empty:
        detail = anomalies[["timestamp", "community_id", "water_demand",
                            "deviation", "severity", "vote_count"]].copy()
        detail["timestamp"] = detail["timestamp"].astype(str)
        detail.columns = ["时间", "小区", "用水量 (m³)", "偏离程度 (σ)",
                          "严重等级", "检测投票数"]
        detail = detail.sort_values("偏离程度 (σ)", ascending=False)
        st.dataframe(detail, use_container_width=True, hide_index=True)

        # 严重等级分布
        st.markdown("### 异常严重等级分布")
        severity_counts = anomalies["severity"].value_counts().reset_index()
        severity_counts.columns = ["等级", "数量"]
        fig_sev = bar_chart(severity_counts, "等级", "数量", "异常严重等级分布")
        st.plotly_chart(fig_sev, use_container_width=True)
    else:
        st.success("未检测到异常数据")

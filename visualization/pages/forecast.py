"""预测分析页面。"""

import streamlit as st
import pandas as pd
from visualization.components.charts import forecast_chart
from analysis.forecasting import forecast_arima


def show(df_demand):
    st.markdown("## 用水量预测")

    with st.expander("⚙️ 预测参数", expanded=False):
        col1, col2, col3 = st.columns(3)
        communities = ["全部"] + sorted(df_demand["community_id"].unique().tolist())
        with col1:
            sel_community = st.selectbox("预测小区", communities, key="f_community")
            forecast_hours = st.slider("预测未来 (小时)", 12, 72, 24, step=12, key="f_hours")
        with col2:
            model_order_p = st.selectbox("ARIMA p (自回归)", [0, 1, 2, 3], index=1, key="f_p")
            model_order_d = st.selectbox("ARIMA d (差分)", [0, 1, 2], index=1, key="f_d")
        with col3:
            model_order_q = st.selectbox("ARIMA q (移动平均)", [0, 1, 2], index=1, key="f_q")
            freq_map = {"小时": "h", "30分钟": "30min"}
            resample_freq = st.radio("数据粒度", list(freq_map.keys()),
                                     horizontal=True, key="f_freq")

    selected_freq = freq_map[resample_freq]
    st.info(f"训练参数: {sel_community} | 预测 {forecast_hours}h | "
            f"ARIMA({model_order_p},{model_order_d},{model_order_q}) | {resample_freq}")

    data = df_demand.copy()
    if sel_community != "全部":
        data = data[data["community_id"] == sel_community]
    if data.empty:
        st.warning("所选小区无数据")
        return

    # 按选定粒度重采样，检查实际时序数据点数
    series_check = data.set_index("timestamp")["water_demand"].resample(selected_freq).mean()
    min_points = {"h": 10, "30min": 20}
    min_req = min_points.get(selected_freq, 10)
    if len(series_check) < min_req:
        st.warning(f"数据量不足：按「{resample_freq}」粒度重采样后仅 {len(series_check)} 个数据点，"
                   f"至少需要 {min_req} 个点才能进行预测。建议切换到更细粒度或等待更多数据采集。")
        return

    with st.spinner("正在训练预测模型..."):
        try:
            result = forecast_arima(data, forecast_hours=min(forecast_hours, 6),
                                    order=(model_order_p, model_order_d, model_order_q),
                                    freq=selected_freq)
        except (ValueError, Exception) as e:
            st.error(f"预测失败: {e}. 建议等待更多数据采集后再试。")
            return

    # 评估指标
    st.markdown("### 模型评估")
    metrics = result["metrics"]
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("MAE", metrics["MAE"])
    with col2:
        st.metric("RMSE", metrics["RMSE"])
    with col3:
        st.metric("MAPE", f"{metrics['MAPE']}%")

    # 预测图表
    st.markdown("### 预测结果")
    fig = forecast_chart(
        result["history"], result["test"], result["prediction"],
        result["future_forecast"],
        result.get("future_ci_lower"), result.get("future_ci_upper"),
    )
    st.plotly_chart(fig, use_container_width=True)

    # 未来预测数据表
    st.markdown("### 未来预测数据")
    future_df = pd.DataFrame({
        "时间": result["future_forecast"].index,
        "预测用水量 (m³/h)": result["future_forecast"].values.round(2),
    })
    if result.get("future_ci_lower") is not None:
        future_df["置信下限"] = result["future_ci_lower"].values.round(2)
        future_df["置信上限"] = result["future_ci_upper"].values.round(2)
    st.dataframe(future_df, use_container_width=True, hide_index=True)

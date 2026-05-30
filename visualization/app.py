"""悦来水厂智慧供水数据平台 — 实时模式。

页面打开即自动生成并显示数据，每 5 秒自动刷新。
"""

import sys
import time
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st
from data.realtime import RealTimeManager
from visualization.pages import overview, history, forecast, anomaly

# ── 页面配置 ──────────────────────────────────────────
st.set_page_config(page_title="悦来水厂智慧供水数据平台", page_icon="💧",
                   layout="wide", initial_sidebar_state="auto")

# ── 初始化：自动启动实时数据生成 ──────────────────────
if "rtm" not in st.session_state:
    rtm = RealTimeManager(seed=42, fast=True)
    rtm.start()
    st.session_state.rtm = rtm
    st.session_state.last_rerun_at = time.time()
else:
    rtm = st.session_state.rtm

# 每次请求都刷新增量数据
rtm.refresh()

# ── 顶部标题与状态栏 ──────────────────────────────────
st.title("🏭 重庆悦来水厂扩建工程 — 智慧供水数据平台")
elapsed = datetime.now() - rtm.start_time if rtm.start_time else None
status_str = (f"🟢 运行中 {int(elapsed.total_seconds()//3600)}h"
              f"{int(elapsed.total_seconds()%3600//60)}m"
              if elapsed else "⏳ 启动中")

st.markdown(f"**{status_str}** | 生成频率 2秒/笔 (快速模式) | "
            f"用水 {len(rtm.demand_df):,} 行 | "
            f"压力 {len(rtm.pressure_df):,} 行 | "
            f"水质 {len(rtm.quality_df):,} 行 | "
            f"气象 {len(rtm.weather_df):,} 行")
st.markdown("---")

# ── 4 个 Tab 页面 ─────────────────────────────────────
tab_overview, tab_history, tab_forecast, tab_anomaly = st.tabs(
    ["📊 概览仪表盘", "📈 历史趋势", "🔮 用水量预测", "⚠️ 异常检测"]
)

with tab_overview:
    try:
        overview.show(rtm.demand_df, rtm.pressure_df)
    except Exception as e:
        st.error(f"概览页面异常: {e}")
with tab_history:
    try:
        history.show(rtm.demand_df, rtm.weather_df)
    except Exception as e:
        st.error(f"历史趋势页面异常: {e}")
with tab_forecast:
    try:
        forecast.show(rtm.demand_df)
    except Exception as e:
        st.error(f"预测页面异常: {e}")
with tab_anomaly:
    try:
        anomaly.show(rtm.demand_df)
    except Exception as e:
        st.error(f"异常检测页面异常: {e}")

# ── 自动刷新（每 5 秒）────────────────────────────────
if time.time() - st.session_state.last_rerun_at >= 5:
    st.session_state.last_rerun_at = time.time()
    st.rerun()

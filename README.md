# 悦来水厂智慧供水数据平台

重庆悦来水厂扩建工程 — 智慧供水数据分析与预测原型系统。

## 项目简介

本系统为悦来水厂扩建工程的智慧平台子系统原型，面向数据分析算法实习生练手使用。系统自行模拟生成居民用水、管网压力、水质和气象数据，提供统计分析、用水量预测、异常检测及可视化展示功能。

## 技术栈

- **Python 3.9+** + **Pandas / NumPy** — 数据处理
- **statsmodels / scikit-learn** — 时序预测与异常检测
- **Streamlit** — 可视化仪表盘
- **Plotly** — 交互式图表

## 项目结构

```
water/
├── data/               # 数据生成模块
│   ├── water_demand.py      # 居民用水数据生成器
│   ├── pipe_pressure.py     # 管网压力数据生成器
│   ├── water_quality.py     # 原水水质数据生成器
│   └── weather.py           # 气象数据生成器
├── analysis/           # 算法分析模块
│   ├── statistics.py        # 统计分析
│   ├── forecasting.py       # ARIMA 用水量预测
│   └── anomaly_detection.py # 异常检测（3σ / IQR / 孤立森林）
├── visualization/      # 可视化仪表盘
│   ├── app.py               # Streamlit 主入口
│   ├── pages/               # 页面模块
│   │   ├── overview.py      # 概览仪表盘
│   │   ├── history.py       # 历史趋势分析
│   │   ├── forecast.py      # 用水量预测
│   │   └── anomaly.py       # 异常检测
│   └── components/
│       └── charts.py        # 可复用图表组件
├── utils/              # 工具函数
│   ├── config.py            # 全局配置
│   └── helpers.py           # 工具函数
├── tests/              # 测试脚本
├── requirements.txt    # Python 依赖
└── README.md           # 本文件
```

## 安装与运行

### 1. 创建环境（推荐 conda）

```bash
conda create -n water python=3.10 -y
conda activate water
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 启动仪表盘

```bash
streamlit run visualization/app.py
```

浏览器将自动打开 `http://localhost:8501`。

## 功能说明

### 数据模拟
所有数据由程序自动模拟生成，包含合理的时序规律：
- **日周期**：早晚双峰（7-9 点、18-21 点用水高峰）
- **周周期**：周末用水量高于工作日
- **季节趋势**：夏季高、冬季低
- **异常事件**：可注入爆管、计量故障、水质异常等

### 概览仪表盘
- 实时 KPI 指标（当前用水量、今日总量、管网压力）
- 近 24 小时用水趋势
- 用水模式热力图（小时 × 星期）
- 各小区用水统计对比

### 历史趋势分析
- 多粒度趋势图（小时/日/月）
- 日周期模式分析
- 用水量与气温关联分析

### 用水量预测
- ARIMA 时序预测模型
- 可配置预测时长（12~72 小时）与模型参数
- 预测曲线 + 置信区间
- 模型评估指标（MAE / RMSE / MAPE）

### 异常检测
- 综合检测（3σ / IQR / 孤立森林多数投票）
- 异常分布可视化
- 异常详情与严重等级分析

## 自定义配置

编辑 `utils/config.py` 可调整模拟参数：
- 小区数量、用户数量
- 数据频率（分钟级/小时级）
- 基准用水量、周期振幅、噪声比例
- 默认时间范围、随机种子

## 许可

本项目仅用于实习教学与原型开发。

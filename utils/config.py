"""全局配置：模拟参数与路径设置。"""

from pathlib import Path

# 项目根目录
ROOT_DIR = Path(__file__).resolve().parent.parent

# 模拟数据存储目录
SIMULATED_DATA_DIR = ROOT_DIR / "data" / "simulated"
SIMULATED_DATA_DIR.mkdir(parents=True, exist_ok=True)

# 数据生成参数
DATA_CONFIG = {
    # 居民用水
    "water_demand": {
        "communities": ["C01", "C02", "C03", "C04", "C05"],
        "users_per_community": 10,  # 每个小区用户/楼栋数
        "freq": "1min",            # 生成频率
        "base_demand": 15.0,       # 基准用水量 (m³/h)
        "amp_diurnal": 10.0,       # 日周期振幅
        "noise_scale": 0.15,       # 噪声比例
        "weekend_boost": 0.12,     # 周末增幅比例
        "summer_peak": 0.25,       # 夏季峰值增幅
        "winter_low": -0.15,       # 冬季低谷降幅
    },
    # 管网压力
    "pipe_pressure": {
        "nodes": ["P01", "P02", "P03", "P04", "P05",
                  "P06", "P07", "P08", "P09", "P10",
                  "P11", "P12", "P13", "P14", "P15"],
        "freq": "1min",
        "base_pressure": 0.40,     # 基准压力 (MPa)
        "amp_diurnal": 0.08,       # 日周期振幅
        "noise_scale": 0.02,
    },
    # 水质
    "water_quality": {
        "sources": ["S01", "S02"],
        "freq": "5min",
        "base_turbidity": 3.0,
        "base_ph": 7.5,
        "base_chlorine": 0.5,
        "base_temperature": 22.0,
    },
    # 气象
    "weather": {
        "stations": ["W01"],
        "freq": "1h",
    },
    # 默认时间范围
    "default_start": "2026-01-01",
    "default_end": "2026-05-24",
    "random_seed": 42,
}

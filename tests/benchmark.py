"""数据生成速度基准测试。"""
import sys, time
sys.path.insert(0, r"d:\Code\PythonWork\water")

from data.water_demand import WaterDemandGenerator
from data.pipe_pressure import PipePressureGenerator
from data.water_quality import WaterQualityGenerator
from data.weather import WeatherGenerator

# 30 天数据
start, end = "2026-01-01", "2026-01-31"

for name, cls in [("water_demand", WaterDemandGenerator),
                   ("pipe_pressure", PipePressureGenerator),
                   ("water_quality", WaterQualityGenerator),
                   ("weather", WeatherGenerator)]:
    t0 = time.time()
    gen = cls()
    df = gen.generate(start, end)
    t = time.time() - t0
    print(f"[{name:15s}] {len(df):>8,} 行 in {t:.2f}s ({len(df)/t:,.0f} 行/s)")

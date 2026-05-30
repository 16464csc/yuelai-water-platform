"""快速集成测试。"""
import sys
sys.path.insert(0, r"d:\Code\PythonWork\water")

from data.water_demand import WaterDemandGenerator
from data.pipe_pressure import PipePressureGenerator
from data.water_quality import WaterQualityGenerator
from data.weather import WeatherGenerator
from analysis.statistics import full_report
from analysis.forecasting import forecast_arima
from analysis.anomaly_detection import anomaly_report

# 生成数据
dg = WaterDemandGenerator()
df = dg.generate("2026-01-01", "2026-01-07")
print(f"[water_demand] {df.shape}")

pg = PipePressureGenerator()
pdf = pg.generate("2026-01-01", "2026-01-03")
print(f"[pipe_pressure] {pdf.shape}")

qg = WaterQualityGenerator()
qdf = qg.generate("2026-01-01", "2026-01-03")
print(f"[water_quality] {qdf.shape}")

wg = WeatherGenerator()
wdf = wg.generate("2026-01-01", "2026-01-07")
print(f"[weather] {wdf.shape}")

# 统计分析
report = full_report(df)
print(f"[statistics] overview: {report['overview']}")

# 预测
fc = forecast_arima(df, forecast_hours=24)
print(f"[forecast] metrics: {fc['metrics']}")

# 异常检测
ar = anomaly_report(df)
anom_count = ar["is_anomaly"].sum()
print(f"[anomaly] total={len(ar)}, anomalies={anom_count} ({anom_count/len(ar)*100:.1f}%)")

print("\n=== ALL TESTS PASSED ===")

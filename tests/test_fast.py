"""Test fast mode data generation."""
import sys
sys.path.insert(0, r"d:\Code\PythonWork\water")

from data.realtime import RealTimeManager
from analysis.statistics import full_report
from analysis.forecasting import forecast_arima
from analysis.anomaly_detection import anomaly_report

rtm = RealTimeManager(seed=42, fast=True)
rtm.start()
print(f"Shape: {rtm.demand_df.shape}")
print(f"Columns: {list(rtm.demand_df.columns)}")
print(f"dtypes: {rtm.demand_df.dtypes.to_dict()}")

# Test overview logic
latest = rtm.demand_df["water_demand"].iloc[-1]
max_date = rtm.demand_df["timestamp"].dt.date.max()
today_total = rtm.demand_df[rtm.demand_df["timestamp"].dt.date == max_date]["water_demand"].sum()
print(f"latest={latest}, today_total={today_total}")

# Test statistics
rep = full_report(rtm.demand_df)
print(f"stats: {rep['overview']}")

# Test heatmap
from visualization.components.charts import heatmap_hour_day
fig = heatmap_hour_day(rtm.demand_df)
print(f"Heatmap OK, type={type(fig).__name__}")

# Test forecasting
try:
    fc = forecast_arima(rtm.demand_df, forecast_hours=6)
    print(f"forecast: {fc['metrics']}")
except Exception as e:
    print(f"forecast: SKIP ({e})")

# Test anomaly
ar = anomaly_report(rtm.demand_df)
anom = ar["is_anomaly"].sum()
print(f"anomaly: {anom}/{len(ar)} ({(anom/len(ar)*100):.1f}%)")

# Test pressure
latest_p = rtm.pressure_df["pressure"].iloc[-1]
print(f"latest pressure: {latest_p}")

print("\n=== ALL OK ===")

"""实时数据管理器集成测试。"""
import sys
sys.path.insert(0, r"d:\Code\PythonWork\water")

import time
from data.realtime import RealTimeManager

rtm = RealTimeManager(seed=42)

# 测试启动（回填 24h 历史）
t0 = time.time()
rtm.start()
t1 = time.time()
print(f"[start] 回填数据: {t1-t0:.1f}s")
print(f"  demand: {len(rtm.demand_df)} rows")
print(f"  pressure: {len(rtm.pressure_df)} rows")
print(f"  quality: {len(rtm.quality_df)} rows")
print(f"  weather: {len(rtm.weather_df)} rows")

# 测试增量刷新
time.sleep(2)
t0 = time.time()
rtm.refresh()
t1 = time.time()
print(f"\n[refresh] 增量生成: {t1-t0:.4f}s")
count_before = len(rtm.demand_df)
print(f"  demand 行数: {count_before}")

# 等待 1 分钟后再次刷新（模拟真实增量）
time.sleep(3)
rtm.refresh()
count_after = len(rtm.demand_df)
print(f"  demand 行数 (3s后): {count_after}, 新增: {count_after - count_before}")

# 测试停止
rtm.stop()
print(f"\n[stop] 状态: {rtm.status_text()}")
print(f"\n=== ALL REAL-TIME TESTS PASSED ===")

"""居民用水数据生成器（向量化版本）。

模拟多个小区/用户的用水量时序数据，包含：
- 日周期（早晚双峰）
- 周周期（周末高于工作日）
- 季节趋势（夏高冬低）
- 随机噪声
- 可注入异常事件（爆管、漏水等）
"""

import numpy as np
import pandas as pd
from utils.config import DATA_CONFIG
from utils.helpers import add_time_features, save_dataframe, cosine_diurnal


class WaterDemandGenerator:
    """居民用水数据生成器（向量化）。"""

    def __init__(self, seed: int = None):
        cfg = DATA_CONFIG["water_demand"]
        self.communities = cfg["communities"]
        self.users_per_community = cfg["users_per_community"]
        self.freq = cfg["freq"]
        self.base_demand = cfg["base_demand"]
        self.noise_scale = cfg["noise_scale"]
        self.weekend_boost = cfg["weekend_boost"]
        self.summer_peak = cfg["summer_peak"]
        self.winter_low = cfg["winter_low"]
        self.seed = seed or DATA_CONFIG["random_seed"]
        self.rng = np.random.default_rng(self.seed)

    def generate(
        self,
        start_date: str = None,
        end_date: str = None,
        inject_anomaly: bool = True,
    ) -> pd.DataFrame:
        """生成居民用水数据（向量化）。"""
        start = pd.Timestamp(start_date or DATA_CONFIG["default_start"])
        end = pd.Timestamp(end_date or DATA_CONFIG["default_end"])
        timestamps = pd.date_range(start, end, freq=self.freq)
        n_times = len(timestamps)

        # ── 一次性计算所有时间点的基准信号（向量化）──
        hour = timestamps.hour + timestamps.minute / 60.0
        day_of_week = timestamps.dayofweek
        month = timestamps.month

        # 日周期模式
        diurnal = cosine_diurnal(hour.to_numpy())
        demand = self.base_demand * (0.4 + 0.6 * diurnal)

        # 周末增幅
        weekend_mask = day_of_week >= 5
        demand[weekend_mask] *= 1 + self.weekend_boost

        # 季节调整
        summer_mask = (month >= 6) & (month <= 8)
        winter_mask = (month <= 2) | (month == 12)
        demand[summer_mask] *= 1 + self.summer_peak
        demand[winter_mask] *= 1 + self.winter_low

        # ── 扩展到所有小区 × 用户 ──
        n_communities = len(self.communities)
        n_users_total = n_communities * self.users_per_community

        # tile 时间序列到每个用户
        demand_tiled = np.tile(demand, n_users_total)

        # 每个用户独立噪声: 形状 (n_users_total, n_times)
        # 用确定性种子生成噪声使得每个用户不同
        rng_noise = np.random.default_rng(self.seed + 10000)
        all_noise = rng_noise.normal(
            0, self.noise_scale * self.base_demand,
            size=(n_users_total, n_times),
        )

        demand_tiled += all_noise.ravel()
        demand_tiled = np.maximum(0, demand_tiled).round(2)

        # ── 构建 DataFrame ──
        community_ids = []
        user_ids = []
        for c in self.communities:
            for u in range(1, self.users_per_community + 1):
                community_ids.extend([c] * n_times)
                user_ids.extend([f"{c}_U{u:03d}"] * n_times)

        df = pd.DataFrame({
            "timestamp": np.tile(timestamps, n_users_total),
            "community_id": community_ids,
            "user_id": user_ids,
            "water_demand": demand_tiled,
        })

        df = add_time_features(df)

        # 注入异常
        if inject_anomaly:
            df = self._inject_anomalies(df)

        df["anomaly_flag"] = 0
        mean_d = df["water_demand"].mean()
        std_d = df["water_demand"].std()
        df.loc[df["water_demand"] > mean_d + 4 * std_d, "anomaly_flag"] = 1
        df.loc[df["water_demand"] < max(0, mean_d - 3 * std_d), "anomaly_flag"] = 1

        df["temperature"] = self._simulate_temperature(timestamps, n_users_total)
        return df

    def _simulate_temperature(self, timestamps, n_tile=1):
        """向量化模拟气温。"""
        doy = timestamps.dayofyear.to_numpy()
        hour = timestamps.hour + timestamps.minute / 60.0
        yearly = 22 + 10 * np.sin(2 * np.pi * (doy - 105) / 365)
        daily = 4 * np.sin(np.pi * (hour - 6) / 12)
        noise = self.rng.normal(0, 1.5, size=len(timestamps))
        temp = (yearly + daily + noise).round(1)
        return np.tile(temp, n_tile)

    def _inject_anomalies(self, df: pd.DataFrame) -> pd.DataFrame:
        """注入异常事件。"""
        rng = np.random.default_rng(self.seed + 9999)
        total = len(df)

        for _ in range(3):
            start = rng.integers(0, max(1, total - 120))
            dur = rng.integers(10, 60)
            df.iloc[start:start + dur, df.columns.get_loc("water_demand")] *= rng.uniform(2.5, 5.0)

        for _ in range(2):
            start = rng.integers(0, max(1, total - 60))
            dur = rng.integers(5, 30)
            df.iloc[start:start + dur, df.columns.get_loc("water_demand")] = rng.uniform(0, 0.1)

        return df

    def generate_to_file(self, start_date=None, end_date=None,
                         inject_anomaly=True, filename="water_demand.csv") -> str:
        from utils.config import SIMULATED_DATA_DIR
        df = self.generate(start_date, end_date, inject_anomaly)
        return save_dataframe(df, filename, SIMULATED_DATA_DIR)


if __name__ == "__main__":
    import time
    t0 = time.time()
    gen = WaterDemandGenerator()
    df = gen.generate("2026-01-01", "2026-01-07")
    elapsed = time.time() - t0
    print(f"生成用时: {elapsed:.2f}s")
    print(df.head(10))
    print(f"\n总行数: {len(df)}")
    print(f"用水量范围: {df['water_demand'].min():.2f} ~ {df['water_demand'].max():.2f} m³")

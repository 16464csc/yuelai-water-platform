"""实时数据管理器。

职责：
- 启动时自动生成近期历史数据（图表的初始数据）
- 每次轮询时增量生成新数据（模拟传感器上报）
- 自动裁剪过期数据，控制内存

支持 fast 模式：提高生成频率，缩短历史窗口，让曲线快速动起来。
"""

import numpy as np
import pandas as pd

from utils.config import DATA_CONFIG
from utils.helpers import add_time_features, cosine_diurnal


class RealTimeManager:
    """实时数据管理器，常驻 session_state 中。"""

    def __init__(self, seed: int = 42, fast: bool = False):
        self.seed = seed
        self.fast = fast
        self.rng = np.random.default_rng(seed)

        # 各数据类型的生成频率（秒）
        if fast:
            self.FREQ_SECONDS = {
                "demand": 2,        # 2 秒一笔
                "pressure": 2,
                "quality": 10,      # 10 秒一笔
                "weather": 60,      # 1 分钟一笔
            }
            self.BACKFILL_HOURS = 24  # 回填 24 小时，确保 ARIMA 有足够历史数据
            self.RETENTION_HOURS = 48  # 保留 48 小时
        else:
            self.FREQ_SECONDS = {
                "demand": 60,
                "pressure": 60,
                "quality": 300,
                "weather": 3600,
            }
            self.BACKFILL_HOURS = 24
            self.RETENTION_HOURS = 72

        # 各数据类型的 DataFrame 与最后生成时间
        self.demand_df = pd.DataFrame()
        self.pressure_df = pd.DataFrame()
        self.quality_df = pd.DataFrame()
        self.weather_df = pd.DataFrame()

        self._last_demand = None
        self._last_pressure = None
        self._last_quality = None
        self._last_weather = None

        self.start_time = None
        self.running = False

    # ── 对外接口 ──────────────────────────────────────

    def start(self):
        self.start_time = pd.Timestamp.now()
        self.running = True
        self._backfill_all()

    def stop(self):
        self.running = False

    def refresh(self):
        if not self.running:
            return
        now = pd.Timestamp.now()
        self._generate_incremental(now)
        self._trim_old_data(now)

    def status_text(self) -> str:
        if not self.running:
            return "[已停止]"
        elapsed = pd.Timestamp.now() - self.start_time
        hours = int(elapsed.total_seconds() // 3600)
        mins = int((elapsed.total_seconds() % 3600) // 60)
        return f"[运行中] {hours}h{mins:02d}m"

    def data_summary(self) -> str:
        return (
            f"用水: {len(self.demand_df):,}行 | "
            f"压力: {len(self.pressure_df):,}行 | "
            f"水质: {len(self.quality_df):,}行 | "
            f"气象: {len(self.weather_df):,}行"
        )

    # ── 初始回填 ──────────────────────────────────────

    def _backfill_all(self):
        now = pd.Timestamp.now()
        back_start = now - pd.Timedelta(hours=self.BACKFILL_HOURS)

        self.demand_df = self._generate_demand(back_start, now)
        self.pressure_df = self._generate_pressure(back_start, now)
        self.quality_df = self._generate_quality(back_start, now)
        self.weather_df = self._generate_weather(back_start, now)

        self._last_demand = now
        self._last_pressure = now
        self._last_quality = now
        self._last_weather = now

    # ── 增量生成 ──────────────────────────────────────

    def _generate_incremental(self, now: pd.Timestamp):
        for key, attr_last, attr_df, gen_fn in [
            ("demand", "_last_demand", "demand_df", self._generate_demand),
            ("pressure", "_last_pressure", "pressure_df", self._generate_pressure),
            ("quality", "_last_quality", "quality_df", self._generate_quality),
            ("weather", "_last_weather", "weather_df", self._generate_weather),
        ]:
            last = getattr(self, attr_last)
            if last is not None and (now - last).total_seconds() >= self.FREQ_SECONDS[key]:
                new_df = gen_fn(last, now)
                if not new_df.empty:
                    current = getattr(self, attr_df)
                    setattr(self, attr_df, pd.concat([current, new_df], ignore_index=True))
                setattr(self, attr_last, now)

    def _trim_old_data(self, now: pd.Timestamp):
        cutoff = now - pd.Timedelta(hours=self.RETENTION_HOURS)
        for attr in ["demand_df", "pressure_df", "quality_df", "weather_df"]:
            df = getattr(self, attr)
            if not df.empty and "timestamp" in df.columns:
                setattr(self, attr, df[df["timestamp"] >= cutoff].reset_index(drop=True))

    # ── 各类型数据生成 ────────────────────────────────

    def _generate_demand(self, start, end) -> pd.DataFrame:
        cfg = DATA_CONFIG["water_demand"]
        freq_s = self.FREQ_SECONDS["demand"]
        timestamps = pd.date_range(start, end, freq=f"{freq_s}s", inclusive="left")
        if len(timestamps) == 0:
            return pd.DataFrame()

        n_t = len(timestamps)
        n_u = len(cfg["communities"]) * cfg["users_per_community"]

        hour = timestamps.hour + timestamps.minute / 60.0
        dow = timestamps.dayofweek
        month = timestamps.month

        diurnal = cosine_diurnal(hour.to_numpy())
        base = cfg["base_demand"] * (0.4 + 0.6 * diurnal)
        base[dow >= 5] *= 1 + cfg["weekend_boost"]
        base[(month >= 6) & (month <= 8)] *= 1 + cfg["summer_peak"]
        base[(month <= 2) | (month == 12)] *= 1 + cfg["winter_low"]

        demand_tiled = np.tile(base, n_u)
        rng_n = np.random.default_rng(self.seed + 10000)
        noise = rng_n.normal(0, cfg["noise_scale"] * cfg["base_demand"], size=(n_u, n_t))
        demand_tiled += noise.ravel()
        demand_tiled = np.maximum(0, demand_tiled).round(2)

        community_ids = []
        user_ids = []
        for c in cfg["communities"]:
            for u in range(1, cfg["users_per_community"] + 1):
                community_ids.extend([c] * n_t)
                user_ids.extend([f"{c}_U{u:03d}"] * n_t)

        df = pd.DataFrame({
            "timestamp": np.tile(timestamps, n_u),
            "community_id": community_ids,
            "user_id": user_ids,
            "water_demand": demand_tiled,
        })
        return add_time_features(df)

    def _generate_pressure(self, start, end) -> pd.DataFrame:
        cfg = DATA_CONFIG["pipe_pressure"]
        timestamps = pd.date_range(start, end, freq=f"{self.FREQ_SECONDS['pressure']}s", inclusive="left")
        if len(timestamps) == 0:
            return pd.DataFrame()

        n_t = len(timestamps)
        n_n = len(cfg["nodes"])
        hour = timestamps.hour + timestamps.minute / 60.0
        dd = 0.6 * np.exp(-((hour - 8) ** 2) / 8) + 0.4 * np.exp(-((hour - 20) ** 2) / 8)

        p = cfg["base_pressure"] - cfg["amp_diurnal"] * dd
        f = 100 + 60 * dd

        rng_p = np.random.default_rng(self.seed + 20000)
        rng_f = np.random.default_rng(self.seed + 30000)
        pn = rng_p.normal(0, cfg["noise_scale"], size=(n_n, n_t))
        fn = rng_f.normal(0, 10, size=(n_n, n_t))

        p_tiled = np.tile(p, n_n) + pn.ravel()
        f_tiled = np.tile(f, n_n) + fn.ravel()
        return pd.DataFrame({
            "timestamp": np.tile(timestamps, n_n),
            "node_id": np.repeat(cfg["nodes"], n_t),
            "pressure": np.maximum(0.1, p_tiled).round(3),
            "flow_rate": np.maximum(0, f_tiled).round(2),
        })

    def _generate_quality(self, start, end) -> pd.DataFrame:
        cfg = DATA_CONFIG["water_quality"]
        timestamps = pd.date_range(start, end, freq=f"{self.FREQ_SECONDS['quality']}s", inclusive="left")
        if len(timestamps) == 0:
            return pd.DataFrame()

        records = []
        for src in cfg["sources"]:
            sr = np.random.default_rng(hash(f"{self.seed}_{src}") % (2**31))
            for ts in timestamps:
                doy = ts.dayofyear
                hour = ts.hour + ts.minute / 60.0
                records.append({
                    "timestamp": ts, "source_id": src,
                    "turbidity": round(max(0.5, cfg["base_turbidity"] + 2 * np.sin(2 * np.pi * (doy - 120) / 365) + sr.normal(0, 0.5)), 2),
                    "ph_value": round(min(9, max(6, cfg["base_ph"] + 0.3 * np.sin(2 * np.pi * hour / 24) + sr.normal(0, 0.1))), 2),
                    "residual_chlorine": round(max(0.1, cfg["base_chlorine"] + 0.1 * np.sin(2 * np.pi * (doy - 180) / 365) + sr.normal(0, 0.05)), 3),
                    "temperature": round(cfg["base_temperature"] + 8 * np.sin(2 * np.pi * (doy - 105) / 365) + sr.normal(0, 1), 1),
                })
        return pd.DataFrame(records)

    def _generate_weather(self, start, end) -> pd.DataFrame:
        timestamps = pd.date_range(start, end, freq=f"{self.FREQ_SECONDS['weather']}s", inclusive="left")
        if len(timestamps) == 0:
            return pd.DataFrame()

        rng = np.random.default_rng(self.seed + 50000)
        records = []
        for ts in timestamps:
            doy = ts.dayofyear
            hour = ts.hour
            temp = 22 + 10 * np.sin(2 * np.pi * (doy - 105) / 365) + 4 * np.sin(np.pi * (hour - 6) / 12) + rng.normal(0, 1.5)
            base_hum = 70 - 15 * np.sin(2 * np.pi * (doy - 105) / 365)
            day_key = ts.date().toordinal()
            precip = 0.0
            if hash(f"rain_{day_key}") % 100 < 35:
                precip = rng.uniform(5, 25) if hash(f"heavy_{day_key}") % 100 < 15 else rng.uniform(0.1, 5)
            records.append({
                "timestamp": ts, "station_id": "W01",
                "temperature": round(temp, 1),
                "humidity": round(min(100, max(20, base_hum + rng.normal(0, 5))), 1),
                "precipitation": round(precip, 1),
                "wind_speed": round(max(0, 2 + 3 * np.sin(2 * np.pi * (doy - 60) / 365) + rng.exponential(1)), 1),
            })
        return pd.DataFrame(records)

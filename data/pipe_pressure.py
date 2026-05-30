"""管网压力数据生成器（向量化版本）。"""

import numpy as np
import pandas as pd
from utils.config import DATA_CONFIG
from utils.helpers import save_dataframe


class PipePressureGenerator:
    """管网压力数据生成器（向量化）。"""

    def __init__(self, seed: int = None):
        cfg = DATA_CONFIG["pipe_pressure"]
        self.nodes = cfg["nodes"]
        self.freq = cfg["freq"]
        self.base_pressure = cfg["base_pressure"]
        self.amp_diurnal = cfg["amp_diurnal"]
        self.noise_scale = cfg["noise_scale"]
        self.seed = seed or DATA_CONFIG["random_seed"]
        self.rng = np.random.default_rng(self.seed)

    def generate(self, start_date=None, end_date=None,
                 inject_anomaly=True) -> pd.DataFrame:
        """向量化生成管网压力数据。"""
        start = pd.Timestamp(start_date or DATA_CONFIG["default_start"])
        end = pd.Timestamp(end_date or DATA_CONFIG["default_end"])
        timestamps = pd.date_range(start, end, freq=self.freq)
        n_times = len(timestamps)
        n_nodes = len(self.nodes)

        hour = timestamps.hour + timestamps.minute / 60.0
        diurnal_demand = (0.6 * np.exp(-((hour - 8) ** 2) / 8)
                          + 0.4 * np.exp(-((hour - 20) ** 2) / 8))

        # 基础压力/流量信号
        pressure = self.base_pressure - self.amp_diurnal * diurnal_demand
        flow_rate = 100 + 60 * diurnal_demand

        # 每个节点不同的噪声
        rng_p = np.random.default_rng(self.seed + 20000)
        rng_f = np.random.default_rng(self.seed + 30000)
        pressure_noise = rng_p.normal(0, self.noise_scale, size=(n_nodes, n_times))
        flow_noise = rng_f.normal(0, 10, size=(n_nodes, n_times))

        # tile + 添加噪声
        pressure_tiled = np.tile(pressure, n_nodes) + pressure_noise.ravel()
        flow_tiled = np.tile(flow_rate, n_nodes) + flow_noise.ravel()

        pressure_tiled = np.maximum(0.1, pressure_tiled).round(3)
        flow_tiled = np.maximum(0, flow_tiled).round(2)

        # 构建 DataFrame
        df = pd.DataFrame({
            "timestamp": np.tile(timestamps, n_nodes),
            "node_id": np.repeat(self.nodes, n_times),
            "pressure": pressure_tiled,
            "flow_rate": flow_tiled,
        })

        if inject_anomaly:
            df = self._inject_anomalies(df)
        df["burst_event"] = self._detect_burst_events(df)
        return df

    def _inject_anomalies(self, df: pd.DataFrame) -> pd.DataFrame:
        rng = np.random.default_rng(self.seed + 8888)
        points_per_node = len(df) // len(self.nodes)
        for _ in range(3):
            node_idx = rng.integers(0, len(self.nodes))
            start = node_idx * points_per_node + rng.integers(0, points_per_node - 60)
            dur = rng.integers(5, 30)
            df.iloc[start:start + dur, df.columns.get_loc("pressure")] *= rng.uniform(0.3, 0.6)
            df.iloc[start:start + dur, df.columns.get_loc("flow_rate")] *= rng.uniform(1.8, 3.0)
        return df

    def _detect_burst_events(self, df: pd.DataFrame) -> pd.Series:
        mean_p = df["pressure"].mean()
        return (df["pressure"] < mean_p * 0.5).astype(int)

    def generate_to_file(self, start_date=None, end_date=None,
                         inject_anomaly=True, filename="pipe_pressure.csv") -> str:
        from utils.config import SIMULATED_DATA_DIR
        df = self.generate(start_date, end_date, inject_anomaly)
        return save_dataframe(df, filename, SIMULATED_DATA_DIR)


if __name__ == "__main__":
    import time
    t0 = time.time()
    gen = PipePressureGenerator()
    df = gen.generate("2026-01-01", "2026-01-07")
    print(f"生成用时: {time.time() - t0:.2f}s, 行数: {len(df)}")
    print(df.head())

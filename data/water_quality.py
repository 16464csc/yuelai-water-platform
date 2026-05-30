"""原水水质数据生成器。

模拟取水口的浊度、pH、余氯、水温等水质指标。
- 各指标在合理范围内波动
- 含日周期与季节趋势
- 可注入水质异常事件
"""

import numpy as np
import pandas as pd
from utils.config import DATA_CONFIG
from utils.helpers import save_dataframe


class WaterQualityGenerator:
    """原水水质数据生成器。"""

    def __init__(self, seed: int = None):
        cfg = DATA_CONFIG["water_quality"]
        self.sources = cfg["sources"]
        self.freq = cfg["freq"]
        self.base_turbidity = cfg["base_turbidity"]
        self.base_ph = cfg["base_ph"]
        self.base_chlorine = cfg["base_chlorine"]
        self.base_temperature = cfg["base_temperature"]
        self.seed = seed or DATA_CONFIG["random_seed"]
        self.rng = np.random.default_rng(self.seed)

    def generate(
        self,
        start_date: str = None,
        end_date: str = None,
        inject_anomaly: bool = True,
    ) -> pd.DataFrame:
        """生成原水水质数据。"""
        start = pd.Timestamp(start_date or DATA_CONFIG["default_start"])
        end = pd.Timestamp(end_date or DATA_CONFIG["default_end"])
        timestamps = pd.date_range(start, end, freq=self.freq)

        records = []
        for source in self.sources:
            source_seed = hash(f"{self.seed}_{source}") % (2**31)
            src_rng = np.random.default_rng(source_seed)

            for ts in timestamps:
                doy = ts.dayofyear
                hour = ts.hour + ts.minute / 60.0

                # 浊度：雨季较高，冬季较低
                turbidity = self.base_turbidity + 2 * np.sin(
                    2 * np.pi * (doy - 120) / 365
                ) + src_rng.normal(0, 0.5)

                # pH：弱碱性，小幅波动
                ph = self.base_ph + 0.3 * np.sin(2 * np.pi * hour / 24) + src_rng.normal(0, 0.1)

                # 余氯：季节性小幅变化
                chlorine = self.base_chlorine + 0.1 * np.sin(
                    2 * np.pi * (doy - 180) / 365
                ) + src_rng.normal(0, 0.05)

                # 水温：跟随气温年周期
                temp = self.base_temperature + 8 * np.sin(
                    2 * np.pi * (doy - 105) / 365
                ) + src_rng.normal(0, 1)

                records.append(
                    {
                        "timestamp": ts,
                        "source_id": source,
                        "turbidity": round(max(0.5, turbidity), 2),
                        "ph_value": round(min(9.0, max(6.0, ph)), 2),
                        "residual_chlorine": round(max(0.1, chlorine), 3),
                        "temperature": round(temp, 1),
                    }
                )

        df = pd.DataFrame(records)

        if inject_anomaly:
            df = self._inject_anomalies(df)

        return df

    def _inject_anomalies(self, df: pd.DataFrame) -> pd.DataFrame:
        """注入水质异常事件（浊度骤升、pH 偏离等）。"""
        rng = np.random.default_rng(self.seed + 7777)
        total = len(df)
        sources_count = len(self.sources)
        points_per_source = total // sources_count

        # 浊度异常：暴雨导致浊度升高
        for _ in range(4):
            src_idx = rng.integers(0, sources_count)
            start_offset = rng.integers(0, points_per_source - 24)
            duration = rng.integers(3, 12)
            idxs = slice(src_idx * points_per_source + start_offset,
                         src_idx * points_per_source + start_offset + duration)
            df.loc[idxs, "turbidity"] *= rng.uniform(2.0, 5.0)

        return df

    def generate_to_file(
        self,
        start_date: str = None,
        end_date: str = None,
        inject_anomaly: bool = True,
        filename: str = "water_quality.csv",
    ) -> str:
        """生成数据并保存到 CSV 文件。"""
        from utils.config import SIMULATED_DATA_DIR

        df = self.generate(start_date, end_date, inject_anomaly)
        return save_dataframe(df, filename, SIMULATED_DATA_DIR)


if __name__ == "__main__":
    gen = WaterQualityGenerator()
    df = gen.generate("2026-01-01", "2026-01-07")
    print(df.head(10))
    print(f"\n总行数: {len(df)}")
    print(f"浊度范围: {df['turbidity'].min():.2f} ~ {df['turbidity'].max():.2f} NTU")

"""气象数据生成器。

模拟气温、湿度、降水量、风速等气象数据。
- 气温：年周期 + 日周期
- 降水量：随机降水事件
- 湿度、风速：周期性 + 噪声
"""

import numpy as np
import pandas as pd
from utils.config import DATA_CONFIG
from utils.helpers import save_dataframe


class WeatherGenerator:
    """气象数据生成器。"""

    def __init__(self, seed: int = None):
        cfg = DATA_CONFIG["weather"]
        self.stations = cfg["stations"]
        self.freq = cfg["freq"]
        self.seed = seed or DATA_CONFIG["random_seed"]
        self.rng = np.random.default_rng(self.seed)

    def generate(
        self,
        start_date: str = None,
        end_date: str = None,
    ) -> pd.DataFrame:
        """生成气象数据。"""
        start = pd.Timestamp(start_date or DATA_CONFIG["default_start"])
        end = pd.Timestamp(end_date or DATA_CONFIG["default_end"])
        timestamps = pd.date_range(start, end, freq=self.freq)

        records = []
        for station in self.stations:
            sta_seed = hash(f"{self.seed}_{station}") % (2**31)
            sta_rng = np.random.default_rng(sta_seed)

            # 降水状态
            rainy_days = set()

            for ts in timestamps:
                doy = ts.dayofyear
                hour = ts.hour

                # 气温：年周期 + 日周期
                temp = 22 + 10 * np.sin(2 * np.pi * (doy - 105) / 365)
                temp += 4 * np.sin(np.pi * (hour - 6) / 12)
                temp += sta_rng.normal(0, 1.5)

                # 湿度：与气温负相关
                base_humidity = 70 - 15 * np.sin(2 * np.pi * (doy - 105) / 365)
                humidity = base_humidity + sta_rng.normal(0, 5)

                # 降水量：基于概率
                precip = 0.0
                # 定义某天是否下雨（通过日期哈希决定，保持一致性）
                day_key = ts.date().toordinal()
                if hash(f"rain_{day_key}_{station}") % 100 < 35:  # 35% 概率下雨
                    # 降雨强度随机
                    if hash(f"heavy_{day_key}_{station}") % 100 < 15:
                        precip = sta_rng.uniform(5, 25)  # 大雨
                    else:
                        precip = sta_rng.uniform(0.1, 5)  # 小雨

                # 风速
                wind = 2 + 3 * np.sin(2 * np.pi * (doy - 60) / 365) + sta_rng.exponential(1)

                records.append(
                    {
                        "timestamp": ts,
                        "station_id": station,
                        "temperature": round(temp, 1),
                        "humidity": round(min(100, max(20, humidity)), 1),
                        "precipitation": round(precip, 1),
                        "wind_speed": round(max(0, wind), 1),
                    }
                )

        return pd.DataFrame(records)

    def generate_to_file(
        self,
        start_date: str = None,
        end_date: str = None,
        filename: str = "weather.csv",
    ) -> str:
        """生成数据并保存到 CSV 文件。"""
        from utils.config import SIMULATED_DATA_DIR

        df = self.generate(start_date, end_date)
        return save_dataframe(df, filename, SIMULATED_DATA_DIR)


if __name__ == "__main__":
    gen = WeatherGenerator()
    df = gen.generate("2026-01-01", "2026-01-07")
    print(df.head(10))
    print(f"\n总行数: {len(df)}")
    print(f"气温范围: {df['temperature'].min():.1f} ~ {df['temperature'].max():.1f} ℃")

"""
Generates a synthetic daily household-power CSV that mirrors the
statistical shape (daily avg/peak power, weekly + seasonal patterns) of the
real dataset this project is designed around:

    UCI / Kaggle "Individual Household Electric Power Consumption" dataset
    https://www.kaggle.com/datasets/uciml/electric-power-consumption-data-set
    (also at https://archive.ics.uci.edu/dataset/235)

That dataset is ~2 million minute-level readings (Date, Time,
Global_active_power in kW, Global_reactive_power, Voltage, Global_intensity,
Sub_metering_1/2/3) for one household near Paris, France, Dec 2006-Nov 2010.
It requires a Kaggle account/API token to download (see ml/README.md), which
this sandboxed environment does not have, so this script produces a
same-shaped SAMPLE dataset for developing and demonstrating the full
pipeline end-to-end. Swap in the real file via preprocess.py's
load_raw_uci_minute_data() for a final, publication-worthy model.

Output: ml/data/sample_household_power_daily.csv
Columns: date, avg_kw, peak_kw, total_kwh
"""

import os

import numpy as np
import pandas as pd

OUT_PATH = os.path.join(os.path.dirname(__file__), "data", "sample_household_power_daily.csv")


def generate(days: int = 1461, seed: int = 42, start_date: str = "2021-01-01") -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    dates = pd.date_range(start=start_date, periods=days, freq="D")

    day_of_year = dates.dayofyear.to_numpy()
    day_of_week = dates.dayofweek.to_numpy()
    year_index = (dates.year - dates.year.min()).to_numpy()

    # Base household load ~0.9 kW average, with:
    #  - winter/summer seasonal bump (heating/cooling) via a cosine over the year
    #  - weekend bump (people home more)
    #  - slow upward trend across years (more appliances added over time)
    #  - autocorrelated noise (so consecutive days aren't independent)
    seasonal = 0.35 * np.cos(2 * np.pi * (day_of_year - 15) / 365.25) ** 2
    weekend_bump = np.where(day_of_week >= 5, 0.15, 0.0)
    yearly_trend = 0.05 * year_index

    noise = rng.normal(0, 0.08, size=days)
    autocorrelated_noise = pd.Series(noise).ewm(alpha=0.3).mean().to_numpy()

    avg_kw = 0.9 + seasonal + weekend_bump + yearly_trend + autocorrelated_noise
    avg_kw = np.clip(avg_kw, 0.15, None)

    # Occasional high-usage days (laundry, guests, AC/heater marathon)
    spike_days = rng.random(days) < 0.06
    avg_kw = avg_kw + spike_days * rng.uniform(0.3, 0.9, size=days)

    peak_kw = avg_kw * rng.uniform(2.2, 3.4, size=days)
    total_kwh = avg_kw * 24.0

    return pd.DataFrame(
        {
            "date": dates.strftime("%Y-%m-%d"),
            "avg_kw": avg_kw.round(4),
            "peak_kw": peak_kw.round(4),
            "total_kwh": total_kwh.round(4),
        }
    )


if __name__ == "__main__":
    df = generate()
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    df.to_csv(OUT_PATH, index=False)
    print(f"Wrote {len(df)} rows to {OUT_PATH}")
    print(df.describe())

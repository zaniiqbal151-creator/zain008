"""
Loads and prepares the daily household-power dataset used to train the
bill-prediction model. Supports two sources:

1. The REAL Kaggle/UCI "Individual Household Electric Power Consumption"
   dataset (minute-level .txt) -> load_raw_uci_minute_data() aggregates it
   to daily avg/peak/total figures.
2. The synthetic SAMPLE dataset shipped in this repo
   (ml/data/sample_household_power_daily.csv, see generate_sample_data.py)
   -> load_sample_daily_data().

get_daily_dataset() picks whichever is available, preferring the real
dataset when present at ml/data/household_power_consumption.txt.
"""

import os

import numpy as np
import pandas as pd

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
REAL_RAW_PATH = os.path.join(DATA_DIR, "household_power_consumption.txt")
SAMPLE_DAILY_PATH = os.path.join(DATA_DIR, "sample_household_power_daily.csv")


def load_raw_uci_minute_data(path: str = REAL_RAW_PATH) -> pd.DataFrame:
    """
    Parses the raw UCI dataset (semicolon-separated, '?' for missing values)
    and aggregates minute-level Global_active_power (kW) readings to daily
    avg_kw / peak_kw / total_kwh.
    """
    df = pd.read_csv(
        path,
        sep=";",
        na_values=["?"],
        usecols=["Date", "Time", "Global_active_power"],
        dtype={"Global_active_power": "float64"},
        low_memory=False,
    )
    df["datetime"] = pd.to_datetime(df["Date"] + " " + df["Time"], format="%d/%m/%Y %H:%M:%S")
    df = df.dropna(subset=["Global_active_power"]).set_index("datetime")

    daily = df["Global_active_power"].resample("D").agg(["mean", "max", "count"])
    daily = daily.rename(columns={"mean": "avg_kw", "max": "peak_kw"})
    # kWh for the day = sum of per-minute kW readings / 60
    daily["total_kwh"] = df["Global_active_power"].resample("D").sum() / 60.0
    # Drop incomplete days (sensor gaps) - expect ~1440 minute readings/day
    daily = daily[daily["count"] > 1300].drop(columns=["count"])
    return daily.dropna()


def load_sample_daily_data(path: str = SAMPLE_DAILY_PATH) -> pd.DataFrame:
    df = pd.read_csv(path, parse_dates=["date"])
    return df.set_index("date")[["avg_kw", "peak_kw", "total_kwh"]]


def get_daily_dataset() -> tuple[pd.DataFrame, str]:
    """Returns (daily_dataframe, source_label)."""
    if os.path.exists(REAL_RAW_PATH):
        return load_raw_uci_minute_data(), "real-uci-dataset"

    if not os.path.exists(SAMPLE_DAILY_PATH):
        from generate_sample_data import generate

        os.makedirs(DATA_DIR, exist_ok=True)
        generate().to_csv(SAMPLE_DAILY_PATH, index=False)

    return load_sample_daily_data(), "synthetic-sample-dataset"

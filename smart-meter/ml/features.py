"""
Shared feature engineering for the bill-prediction model.

Both train.py (offline training on the Kaggle/UCI dataset) and the Flask
backend's ml_service.py (online inference on live sensor readings) import
this module so training and inference always compute features the exact
same way.
"""

FEATURE_COLUMNS = [
    "avg_kw",
    "peak_kw",
    "total_kwh",
    "rolling_7d_avg_kwh",
    "rolling_30d_avg_kwh",
    "day_of_week",
    "is_weekend",
    "month",
]


def build_feature_row(
    avg_kw: float,
    peak_kw: float,
    total_kwh: float,
    rolling_7d_avg_kwh: float,
    rolling_30d_avg_kwh: float,
    day_of_week: int,
    month: int,
):
    """Return a feature vector (list, matching FEATURE_COLUMNS order)."""
    is_weekend = 1 if day_of_week >= 5 else 0
    return [
        avg_kw,
        peak_kw,
        total_kwh,
        rolling_7d_avg_kwh,
        rolling_30d_avg_kwh,
        day_of_week,
        is_weekend,
        month,
    ]


def add_daily_features(daily_df):
    """
    Given a DataFrame indexed by calendar date with columns
    ['avg_kw', 'peak_kw', 'total_kwh'], add the rolling/calendar feature
    columns used for training. Returns the augmented DataFrame (input is
    not mutated).
    """
    df = daily_df.copy()
    df["rolling_7d_avg_kwh"] = df["total_kwh"].rolling(window=7, min_periods=1).mean()
    df["rolling_30d_avg_kwh"] = df["total_kwh"].rolling(window=30, min_periods=1).mean()
    df["day_of_week"] = df.index.dayofweek
    df["is_weekend"] = (df["day_of_week"] >= 5).astype(int)
    df["month"] = df.index.month
    return df


def add_target_next_30day_kwh(daily_df):
    """
    Add a 'target_next_30day_kwh' column: the sum of total_kwh over the
    NEXT 30 days (t+1 .. t+30) for each row. Rows too close to the end of
    the series (fewer than 30 future days available) get NaN and should
    be dropped before training.
    """
    df = daily_df.copy()
    future_sum = df["total_kwh"][::-1].rolling(window=30, min_periods=30).sum()[::-1]
    # future_sum currently includes day t itself; shift so it's strictly t+1..t+30
    df["target_next_30day_kwh"] = future_sum.shift(-1)
    return df

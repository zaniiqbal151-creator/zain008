"""
Loads the trained XGBoost bill-prediction model and turns recent
sensor_readings rows into a monthly bill prediction.

Feature engineering here MUST match ml/features.py exactly (it is the same
module — imported directly from ../ml so there is only one implementation).
"""

import os
import sys
from datetime import datetime

import joblib

from config import Config
from tariff import calculate_bill

ML_DIR = os.path.join(os.path.dirname(__file__), "..", "ml")
sys.path.insert(0, os.path.abspath(ML_DIR))
from features import build_feature_row  # noqa: E402

_model = None
_model_load_error = None


def _load_model():
    global _model, _model_load_error
    if _model is not None or _model_load_error is not None:
        return
    try:
        _model = joblib.load(Config.ML_MODEL_PATH)
    except Exception as exc:  # noqa: BLE001 - want to surface any load failure via the API
        _model_load_error = str(exc)


def _daily_aggregates(readings):
    """
    Groups SensorReading rows by calendar date and returns a list of dicts
    sorted ascending by date: {date, avg_kw, peak_kw, total_kwh}.

    total_kwh is approximated as avg_kw * 24, mirroring how the training
    dataset's daily figures were derived. For a day with only a few hours of
    readings (e.g. a short live demo run), this extrapolates that day's
    average draw across a full day - a reasonable approximation for a
    "predict from current trend" feature, not an exact meter reading.
    """
    by_date = {}
    for r in readings:
        d = r.timestamp.date()
        by_date.setdefault(d, []).append(r.watts)

    rows = []
    for d in sorted(by_date.keys()):
        watts_list = by_date[d]
        avg_kw = (sum(watts_list) / len(watts_list)) / 1000.0
        peak_kw = max(watts_list) / 1000.0
        total_kwh = avg_kw * 24.0
        rows.append({"date": d, "avg_kw": avg_kw, "peak_kw": peak_kw, "total_kwh": total_kwh})
    return rows


def predict_monthly_bill(readings):
    """
    readings: list of SensorReading ORM objects (any order), ideally
    covering at least the last few days for a meaningful trend.

    Returns a dict with the prediction, or {"error": ...} if the model isn't
    available or there isn't enough data yet.
    """
    _load_model()
    if _model_load_error:
        return {"error": f"model not available: {_model_load_error}"}

    if not readings:
        return {"error": "no sensor readings yet - cannot predict a trend"}

    daily = _daily_aggregates(readings)

    # Rolling 7d/30d averages over whatever daily history we actually have.
    kwh_series = [row["total_kwh"] for row in daily]
    rolling_7d = sum(kwh_series[-7:]) / len(kwh_series[-7:])
    rolling_30d = sum(kwh_series[-30:]) / len(kwh_series[-30:])

    latest = daily[-1]
    latest_date: datetime = latest["date"]

    feature_row = build_feature_row(
        avg_kw=latest["avg_kw"],
        peak_kw=latest["peak_kw"],
        total_kwh=latest["total_kwh"],
        rolling_7d_avg_kwh=rolling_7d,
        rolling_30d_avg_kwh=rolling_30d,
        day_of_week=latest_date.weekday(),
        month=latest_date.month,
    )

    predicted_next_30day_kwh = float(_model.predict([feature_row])[0])
    predicted_next_30day_kwh = max(predicted_next_30day_kwh, 0.0)
    predicted_bill = calculate_bill(predicted_next_30day_kwh)

    return {
        "predicted_next_30day_kwh": round(predicted_next_30day_kwh, 2),
        "predicted_bill": predicted_bill,
        "currency": Config.CURRENCY,
        "based_on_days": len(daily),
        "current_avg_kw": round(latest["avg_kw"], 3),
        "trend_basis_date": latest_date.isoformat(),
    }

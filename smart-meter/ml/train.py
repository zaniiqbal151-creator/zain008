"""
Trains an XGBoost regression model that predicts a household's electricity
consumption for the NEXT 30 days (and thus its predicted bill) from its
recent daily usage pattern.

Run:
    cd smart-meter/ml
    pip install -r requirements.txt
    python train.py

Produces:
    ml/model/bill_predictor.pkl   (scikit-learn Pipeline: StandardScaler + XGBRegressor)
    ml/model/metadata.json        (feature list, dataset source, R2/MAE, tariff snapshot)

See ml/README.md for the dataset, feature, and evaluation write-up.
"""

import json
import os
import sys
from datetime import datetime, timezone

import joblib
import numpy as np
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor

from features import FEATURE_COLUMNS, add_daily_features, add_target_next_30day_kwh
from preprocess import get_daily_dataset

# backend/tariff.py + backend/config.py are reused here so the model is
# trained against the exact billing formula the Flask API applies at
# inference time.
BACKEND_DIR = os.path.join(os.path.dirname(__file__), "..", "backend")
sys.path.insert(0, os.path.abspath(BACKEND_DIR))
from config import Config  # noqa: E402
from tariff import calculate_bill  # noqa: E402

MODEL_DIR = os.path.join(os.path.dirname(__file__), "model")
MODEL_PATH = os.path.join(MODEL_DIR, "bill_predictor.pkl")
METADATA_PATH = os.path.join(MODEL_DIR, "metadata.json")


def main():
    daily, source = get_daily_dataset()
    print(f"Loaded {len(daily)} daily rows from source: {source}")

    daily = add_daily_features(daily)
    daily = add_target_next_30day_kwh(daily)
    dataset = daily.dropna(subset=FEATURE_COLUMNS + ["target_next_30day_kwh"]).sort_index()
    print(f"{len(dataset)} rows usable after feature/target engineering (need 30 future days per row)")

    X = dataset[FEATURE_COLUMNS].to_numpy()
    y = dataset["target_next_30day_kwh"].to_numpy()

    # Chronological split (no shuffling) - the last 20% of days is the test set,
    # which is the honest way to evaluate a time-series forecasting model.
    split_idx = int(len(dataset) * 0.8)
    X_train, X_test = X[:split_idx], X[split_idx:]
    y_train, y_test = y[:split_idx], y[split_idx:]

    pipeline = Pipeline(
        steps=[
            ("scaler", StandardScaler()),
            (
                "xgb",
                XGBRegressor(
                    n_estimators=300,
                    max_depth=4,
                    learning_rate=0.05,
                    subsample=0.8,
                    colsample_bytree=0.8,
                    random_state=42,
                    objective="reg:squarederror",
                ),
            ),
        ]
    )

    pipeline.fit(X_train, y_train)
    y_pred = pipeline.predict(X_test)

    r2 = r2_score(y_test, y_pred)
    mae_kwh = mean_absolute_error(y_test, y_pred)
    mae_bill = float(np.mean([
        abs(calculate_bill(true) - calculate_bill(pred)) for true, pred in zip(y_test, y_pred)
    ]))

    print(f"R2:  {r2:.4f}")
    print(f"MAE: {mae_kwh:.2f} kWh  (~{mae_bill:.2f} {Config.CURRENCY} bill error)")

    os.makedirs(MODEL_DIR, exist_ok=True)
    joblib.dump(pipeline, MODEL_PATH)

    metadata = {
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "dataset_source": source,
        "n_rows_total": int(len(dataset)),
        "n_rows_train": int(len(X_train)),
        "n_rows_test": int(len(X_test)),
        "feature_columns": FEATURE_COLUMNS,
        "target": "sum of total_kwh over the next 30 days",
        "model": "sklearn Pipeline(StandardScaler, XGBRegressor)",
        "metrics": {
            "r2": round(float(r2), 4),
            "mae_kwh": round(float(mae_kwh), 2),
            "mae_bill_approx": round(mae_bill, 2),
        },
    }
    with open(METADATA_PATH, "w") as f:
        json.dump(metadata, f, indent=2)

    print(f"Saved model to {MODEL_PATH}")
    print(f"Saved metadata to {METADATA_PATH}")


if __name__ == "__main__":
    main()

# ML — Monthly Bill Predictor

Predicts a household's electricity consumption (and resulting bill) for the
**next 30 days** from its recent daily usage pattern, using an XGBoost
regressor.

## Dataset

**[UCI / Kaggle "Individual Household Electric Power Consumption"](https://www.kaggle.com/datasets/uciml/electric-power-consumption-data-set)**
(also hosted at the [UCI ML Repository](https://archive.ics.uci.edu/dataset/235)).

- ~2,075,259 minute-level readings from a single household near Sceaux,
  France, December 2006 – November 2010.
- Columns used: `Date`, `Time`, `Global_active_power` (kW). The dataset also
  has `Global_reactive_power`, `Voltage`, `Global_intensity`, and three
  `Sub_metering_*` columns (kitchen/laundry/water-heater+AC) which aren't
  needed for this model but are available for future work (e.g.
  appliance-level disaggregation).
- Chosen because its unit (instantaneous active power, kW) is exactly what
  the ESP32 firmware measures (V × I), so the model's input features line up
  directly with what the live sensor produces — no unit conversion or
  proxy features needed.

**Getting the real dataset** (requires a free Kaggle account):

```bash
pip install kaggle
# place your kaggle.json API token in ~/.kaggle/kaggle.json first
kaggle datasets download -d uciml/electric-power-consumption-data-set -p ml/data --unzip
mv "ml/data/household_power_consumption.txt" ml/data/household_power_consumption.txt
python train.py   # preprocess.py auto-detects and prefers this file
```

**Sample dataset (ships with this repo, used by default):** this sandboxed
build environment has no Kaggle credentials, so `generate_sample_data.py`
synthesizes a *same-shaped* daily dataset (`data/sample_household_power_daily.csv`)
— same columns, weekly/seasonal patterns, and value ranges the real dataset
would produce once aggregated to daily — so the full pipeline (`preprocess.py`
→ `features.py` → `train.py` → saved model) runs and is testable end-to-end
out of the box. `preprocess.get_daily_dataset()` automatically switches to the
real file the moment `ml/data/household_power_consumption.txt` exists, with
**no code changes needed**. Swap it in before your final defense for
real-world results.

## Pipeline

1. `preprocess.py` — aggregates minute-level readings to **daily**
   `avg_kw`, `peak_kw`, `total_kwh` (or reads the pre-aggregated sample CSV).
2. `features.py` — shared feature engineering, imported by both `train.py`
   and the Flask backend's `ml_service.py` so training and live inference
   compute features identically:

   | feature                | meaning                                    |
   |-------------------------|---------------------------------------------|
   | `avg_kw`                | mean power draw that day                    |
   | `peak_kw`                | max power draw that day                     |
   | `total_kwh`             | energy used that day                        |
   | `rolling_7d_avg_kwh`    | 7-day rolling mean of `total_kwh`            |
   | `rolling_30d_avg_kwh`   | 30-day rolling mean of `total_kwh`           |
   | `day_of_week`, `is_weekend`, `month` | calendar/seasonality signals    |

   **Target**: `target_next_30day_kwh` — the sum of `total_kwh` over the
   *next* 30 days after the feature row's date (a forward-looking window, so
   the model genuinely forecasts rather than nowcasts).
3. `train.py` — trains `Pipeline(StandardScaler, XGBRegressor)`, using a
   **chronological 80/20 split** (not shuffled — this is a forecasting
   problem, so the test set must be strictly in the future relative to
   training data). Saves the fitted pipeline with `joblib`.
4. Backend `ml_service.py` loads `model/bill_predictor.pkl`, builds the same
   feature vector from recent `sensor_readings` rows, predicts
   `next_30day_kwh`, and converts it to a currency figure with
   `backend/tariff.py`'s tiered slab calculator (shared, not duplicated
   logic — `train.py` imports the same `tariff.py` to report bill-equivalent
   error during evaluation).

## Model evaluation

Run `python train.py` to reproduce. Current results on the shipped sample
dataset (regenerate with `python generate_sample_data.py`, then `python
train.py`; numbers will differ slightly on the real Kaggle dataset):

| Metric | Value |
|---|---|
| Dataset source | `synthetic-sample-dataset` (see above) |
| Rows (after feature/target engineering) | 1,431 |
| Train / test split | chronological 80% / 20% |
| **R²** | **0.72** |
| **MAE** | **~34.6 kWh** (~1,556 PKR at the sample tariff) |

R² of ~0.7 on a 30-day-ahead forecast from only 8 lightweight features is a
reasonable baseline for a household with genuine day-to-day variance; the
rolling-average features do most of the work (a household's near-future
usage correlates strongly with its recent trend), while the calendar
features capture weekly/seasonal structure. `metadata.json` next to the
saved model records the exact metrics, feature list, and dataset source used
to produce it, so results are always traceable to how the model was trained.

### Ideas to improve further
- Train on the real 4-year UCI dataset instead of the sample (more genuine
  seasonal cycles across multiple years).
- Add weather data (temperature) as a feature — heating/cooling load is a
  major driver of household power use.
- Add the dataset's `Sub_metering_*` columns as appliance-category features.
- Hyperparameter search (`GridSearchCV`/`Optuna`) over `max_depth`,
  `n_estimators`, `learning_rate`.

## Files

```
ml/
├── generate_sample_data.py   # synthesizes the sample dataset (see Dataset above)
├── preprocess.py              # raw UCI .txt -> daily aggregates, or loads the sample CSV
├── features.py                # shared feature engineering (train + inference)
├── train.py                   # trains + evaluates + saves the model
├── data/
│   └── sample_household_power_daily.csv
├── model/
│   ├── bill_predictor.pkl     # trained sklearn Pipeline (StandardScaler + XGBRegressor)
│   └── metadata.json          # features, dataset source, R2/MAE, training timestamp
└── requirements.txt
```

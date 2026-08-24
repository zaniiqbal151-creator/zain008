# Smart Energy Meter — Load Prediction & Load-Shedding Advisor

A full-stack system for a home electricity meter that:

- ingests live current/voltage readings from an ESP32 (or a simulator),
- predicts the upcoming electricity bill from the household's recent usage
  trend using an XGBoost model, and
- during high-load / load-shedding windows, recommends which registered
  appliances to turn off first (lowest priority first) to get under a
  target kW threshold.

Built as a BSCS Final Year Project.

## Tech stack

| Layer | Tech |
|---|---|
| Backend | Python, Flask, REST API, SQLAlchemy |
| Database | SQLite by default (zero setup); switches to MySQL by setting one env var |
| ML | XGBoost + scikit-learn, trained on the UCI/Kaggle "Individual Household Electric Power Consumption" dataset |
| Frontend | React (Vite), Tailwind CSS v4, Recharts |
| Firmware | ESP32 (Arduino/C++), ACS712 current sensor |

## Project layout

```
smart-meter/
├── backend/       Flask REST API, SQLAlchemy models, ML inference, simulator
├── ml/            Dataset prep, feature engineering, XGBoost training, saved model
├── frontend/      React + Vite + Tailwind dashboard
├── firmware/      ESP32 .ino sketch + wiring guide
└── README.md      you are here
```

Each subfolder has its own README with more detail:
[`ml/README.md`](ml/README.md) (dataset + model evaluation),
[`firmware/README.md`](firmware/README.md) (wiring + flashing).

## Screenshot

The dashboard uses a dark charcoal (`#10151a` / `#161c22`) + copper/amber
(`#e8934a`) "utility meter" aesthetic: JetBrains Mono for numeric readouts
(kW, bill figures, wattages), Space Grotesk for headings. It shows a live
load gauge, predicted monthly bill, a 24h usage trend chart, the appliance
list with toggle switches and priority badges, and a load-shedding advisory
banner — all wired to the real backend, no mock data.

## Quick start

You need Python 3.10+ and Node 18+.

### 1. Backend + database

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python app.py          # runs on http://localhost:5000, creates the SQLite DB on first run
```

In a second terminal, seed some example appliances and (optionally)
backfill history so the charts/predictions have data immediately:

```bash
source .venv/bin/activate
python seed_appliances.py
python simulator.py backfill --days 45   # synthetic history, or skip and use `live` below
python simulator.py live                 # keeps posting a reading every few seconds
```

`simulator.py` mimics the ESP32 exactly (same JSON payload to the same
endpoint), so you can develop and demo the whole system with no hardware
at all. See [Switching to MySQL](#switching-to-mysql) below if you don't
want SQLite.

### 2. ML model

A trained model is already committed at `ml/model/bill_predictor.pkl` (see
[`ml/README.md`](ml/README.md) for the dataset and evaluation write-up), so
the backend's `/api/predict/bill` endpoint works out of the box. To
retrain it:

```bash
cd ml
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python generate_sample_data.py   # only needed if ml/data/sample_household_power_daily.csv is missing
python train.py
```

### 3. Frontend

```bash
cd frontend
npm install
npm run dev             # http://localhost:5173
```

The frontend reads the backend URL from `VITE_API_URL` (see
`.env.development`, defaults to `http://localhost:5000`). Open
http://localhost:5173 — every panel is live-polling the real Flask API.

### 4. ESP32 firmware (or keep using the simulator)

See [`firmware/README.md`](firmware/README.md) for wiring (ACS712 current
sensor + voltage divider) and flashing instructions. The firmware POSTs the
exact same JSON shape as `simulator.py`, so you can develop the whole stack
with the simulator and swap in real hardware later with no backend/frontend
changes.

## API overview

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/readings` | Ingest one sensor reading `{voltage, current, watts?}` |
| GET | `/api/readings/live` | Recent readings + current kW (for the live gauge) |
| GET | `/api/readings/history?granularity=hourly\|daily&limit=N` | Aggregated historical usage |
| GET | `/api/predict/bill` | Predicted bill for the next 30 days, from recent trend |
| GET | `/api/loadshedding/recommend?target_kw=N` | Appliances to shed to get under `target_kw` |
| GET/POST | `/api/appliances` | List / create appliances |
| PUT/DELETE | `/api/appliances/<id>` | Update / delete an appliance |
| PATCH | `/api/appliances/<id>/toggle` | Flip an appliance's on/off state |
| POST | `/api/auth/register`, `/api/auth/login` | Basic optional auth (not enforced on the routes above yet) |

## Database schema

- **sensor_readings** — `id, timestamp, voltage, current, watts`
- **appliances** — `id, name, room, wattage, priority (essential/high/medium/low), is_on`
- **users** — `id, username, password_hash` (basic auth scaffold, optional)

## Switching to MySQL

The backend defaults to a local SQLite file
(`backend/instance/smart_meter.db`) so it runs with zero setup. To use
MySQL instead:

```bash
# create the database first, e.g.:
#   mysql -u root -p -e "CREATE DATABASE smart_meter"

cd backend
cp .env.example .env
# edit .env:
#   DATABASE_URL=mysql+pymysql://smart_meter_user:password@localhost:3306/smart_meter

python app.py   # SQLAlchemy creates the tables in MySQL on first run
```

No application code changes needed — all queries go through SQLAlchemy.

## Configuring the tariff

`backend/config.py` has an illustrative tiered electricity tariff
(`TARIFF_SLABS`, PKR/unit) used both by `/api/predict/bill` and by
`ml/train.py` (which imports the same `backend/tariff.py` so the model's
reported bill error matches what the API will actually compute). Edit
those slabs to match your own utility's real rates.

## Notes on the ML prediction

`/api/predict/bill` builds features from the household's actual
`sensor_readings` history (rolling averages, day-of-week, etc. — see
`ml/README.md`) and needs at least one day of data to return a prediction.
Run `simulator.py backfill` first if you want a meaningful prediction
immediately rather than waiting for `live` mode to accumulate history.

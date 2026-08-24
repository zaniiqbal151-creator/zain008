"""
Central configuration for the Flask backend.

Database: defaults to a local SQLite file so the project runs with zero
setup. To switch to MySQL, set the DATABASE_URL environment variable, e.g.:

    DATABASE_URL=mysql+pymysql://user:password@localhost:3306/smart_meter

SQLAlchemy (via routes/models) never hard-codes SQLite-specific syntax, so
no code changes are needed to switch — only this connection string.
"""

import os

from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))
INSTANCE_DIR = os.path.join(BASE_DIR, "instance")
os.makedirs(INSTANCE_DIR, exist_ok=True)

DEFAULT_SQLITE_URL = f"sqlite:///{os.path.join(INSTANCE_DIR, 'smart_meter.db')}"


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-change-me")
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", DEFAULT_SQLITE_URL)
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    ML_MODEL_PATH = os.environ.get(
        "ML_MODEL_PATH", os.path.join(BASE_DIR, "..", "ml", "model", "bill_predictor.pkl")
    )
    ML_METADATA_PATH = os.environ.get(
        "ML_METADATA_PATH", os.path.join(BASE_DIR, "..", "ml", "model", "metadata.json")
    )

    # Illustrative tiered residential electricity tariff (PKR / unit, 1 unit = 1 kWh).
    # These are EXAMPLE slabs for demo purposes only, not official utility rates.
    # Override by editing TARIFF_SLABS below to match your country/utility.
    TARIFF_SLABS = [
        (100, 10.0),   # first 100 units @ 10.0 / unit
        (200, 15.0),   # next 100 units (101-200) @ 15.0 / unit
        (300, 20.0),   # next 100 units (201-300) @ 20.0 / unit
        (700, 30.0),   # next 400 units (301-700) @ 30.0 / unit
        (float("inf"), 45.0),  # everything above 700 units @ 45.0 / unit
    ]
    TARIFF_FIXED_CHARGE = 200.0  # flat monthly meter/service charge
    CURRENCY = "PKR"

    # Live readings considered "recent" for the live gauge (seconds)
    LIVE_WINDOW_SECONDS = 300

    CORS_ORIGINS = os.environ.get("CORS_ORIGINS", "*")

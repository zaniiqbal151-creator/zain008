from datetime import datetime, timedelta, timezone

from flask import Blueprint, jsonify

import ml_service
from models import SensorReading

bp = Blueprint("predictions", __name__, url_prefix="/api/predict")


@bp.get("/bill")
def predict_bill():
    """Predicted monthly bill based on the household's recent usage trend."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=35)
    readings = (
        SensorReading.query.filter(SensorReading.timestamp >= cutoff)
        .order_by(SensorReading.timestamp.asc())
        .all()
    )
    result = ml_service.predict_monthly_bill(readings)

    if "error" in result:
        return jsonify(result), 503

    return jsonify(result)

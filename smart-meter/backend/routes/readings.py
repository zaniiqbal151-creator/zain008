from collections import OrderedDict
from datetime import datetime, timedelta, timezone

from flask import Blueprint, jsonify, request

from extensions import db
from models import SensorReading

bp = Blueprint("readings", __name__, url_prefix="/api/readings")


@bp.post("")
def ingest_reading():
    """
    Ingest one sensor reading. Used by both the ESP32 firmware and the
    backend simulator (simulator.py).

    Body JSON: {"voltage": 230.1, "current": 2.5, "watts": 575.25 (optional),
                "timestamp": "2026-08-24T12:00:00Z" (optional, defaults to now)}
    """
    data = request.get_json(silent=True) or {}

    try:
        voltage = float(data["voltage"])
        current = float(data["current"])
    except (KeyError, TypeError, ValueError):
        return jsonify({"error": "voltage and current are required numeric fields"}), 400

    watts = data.get("watts")
    watts = float(watts) if watts is not None else voltage * current

    timestamp_raw = data.get("timestamp")
    if timestamp_raw:
        try:
            timestamp = datetime.fromisoformat(timestamp_raw.replace("Z", "+00:00"))
        except ValueError:
            return jsonify({"error": "timestamp must be ISO 8601"}), 400
    else:
        timestamp = datetime.now(timezone.utc)

    reading = SensorReading(timestamp=timestamp, voltage=voltage, current=current, watts=watts)
    db.session.add(reading)
    db.session.commit()

    return jsonify(reading.to_dict()), 201


@bp.get("/live")
def live_readings():
    """
    Recent readings (default: last 5 minutes) plus the latest single
    reading, for the frontend's live load gauge.
    """
    window_seconds = request.args.get("window_seconds", 300, type=int)
    cutoff = datetime.now(timezone.utc) - timedelta(seconds=window_seconds)

    readings = (
        SensorReading.query.filter(SensorReading.timestamp >= cutoff)
        .order_by(SensorReading.timestamp.asc())
        .all()
    )
    latest = SensorReading.query.order_by(SensorReading.timestamp.desc()).first()

    return jsonify(
        {
            "readings": [r.to_dict() for r in readings],
            "latest": latest.to_dict() if latest else None,
            "current_kw": round(latest.watts / 1000.0, 3) if latest else 0.0,
        }
    )


@bp.get("/history")
def history():
    """
    Aggregated historical usage.

    Query params:
      granularity: "hourly" (default) or "daily"
      limit: number of buckets to return, most recent last (default 24)
    """
    granularity = request.args.get("granularity", "hourly")
    limit = request.args.get("limit", 24, type=int)

    if granularity not in ("hourly", "daily"):
        return jsonify({"error": "granularity must be 'hourly' or 'daily'"}), 400

    now = datetime.now(timezone.utc)
    if granularity == "hourly":
        window_start = now - timedelta(hours=limit)
    else:
        window_start = now - timedelta(days=limit)

    readings = (
        SensorReading.query.filter(SensorReading.timestamp >= window_start)
        .order_by(SensorReading.timestamp.asc())
        .all()
    )

    buckets = OrderedDict()
    for r in readings:
        ts = r.timestamp
        if granularity == "hourly":
            key = ts.strftime("%Y-%m-%dT%H:00:00")
        else:
            key = ts.strftime("%Y-%m-%d")
        bucket = buckets.setdefault(key, {"watts_sum": 0.0, "watts_max": 0.0, "count": 0})
        bucket["watts_sum"] += r.watts
        bucket["watts_max"] = max(bucket["watts_max"], r.watts)
        bucket["count"] += 1

    result = []
    for key, b in buckets.items():
        avg_watts = b["watts_sum"] / b["count"]
        result.append(
            {
                "bucket": key,
                "avg_kw": round(avg_watts / 1000.0, 3),
                "peak_kw": round(b["watts_max"] / 1000.0, 3),
                "avg_watts": round(avg_watts, 1),
                "sample_count": b["count"],
            }
        )

    return jsonify({"granularity": granularity, "buckets": result})

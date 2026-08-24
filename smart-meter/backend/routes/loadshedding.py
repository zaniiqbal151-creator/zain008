from flask import Blueprint, jsonify, request

from models import PRIORITY_SHED_ORDER, Appliance, SensorReading

bp = Blueprint("loadshedding", __name__, url_prefix="/api/loadshedding")

DEFAULT_TARGET_KW = 3.0


def _current_load_kw():
    """
    Prefer the live sensor reading; fall back to summing "on" appliances'
    rated wattage if no sensor data has arrived yet (e.g. simulator/ESP32
    not running).
    """
    latest = SensorReading.query.order_by(SensorReading.timestamp.desc()).first()
    if latest:
        return latest.watts / 1000.0, "sensor"

    on_appliances = Appliance.query.filter_by(is_on=True).all()
    total_watts = sum(a.wattage for a in on_appliances)
    return total_watts / 1000.0, "appliance_wattage_sum"


@bp.get("/recommend")
def recommend():
    """
    Recommends which "on" appliances to shed (lowest priority first) to get
    the household under a target kW threshold.

    Query params:
      target_kw: threshold to stay under (default 3.0 kW, or set
                 SMART_METER_TARGET_KW-style logic per your grid's contracted load)
    """
    target_kw = request.args.get("target_kw", DEFAULT_TARGET_KW, type=float)
    current_kw, load_source = _current_load_kw()

    if current_kw <= target_kw:
        return jsonify(
            {
                "action": "none",
                "message": "Load is within target, no shedding needed.",
                "current_kw": round(current_kw, 3),
                "target_kw": target_kw,
                "load_source": load_source,
            }
        )

    on_appliances = Appliance.query.filter_by(is_on=True).all()
    priority_rank = {p: i for i, p in enumerate(PRIORITY_SHED_ORDER)}
    on_appliances.sort(key=lambda a: (priority_rank.get(a.priority, 99), -a.wattage))

    remaining_excess_kw = current_kw - target_kw
    to_shed = []
    for appliance in on_appliances:
        if remaining_excess_kw <= 0:
            break
        to_shed.append(appliance)
        remaining_excess_kw -= appliance.wattage / 1000.0

    projected_kw = current_kw - sum(a.wattage for a in to_shed) / 1000.0
    target_reached = projected_kw <= target_kw

    return jsonify(
        {
            "action": "shed" if to_shed else "none",
            "current_kw": round(current_kw, 3),
            "target_kw": target_kw,
            "load_source": load_source,
            "projected_kw_after_shedding": round(projected_kw, 3),
            "target_reached": target_reached,
            "recommended_to_turn_off": [a.to_dict() for a in to_shed],
            "message": (
                "Turn off the listed appliances (lowest priority first) to get under target."
                if to_shed
                else "No 'on' appliances registered to shed."
            ),
        }
    )

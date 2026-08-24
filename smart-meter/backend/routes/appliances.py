from flask import Blueprint, jsonify, request

from extensions import db
from models import PRIORITY_LEVELS, Appliance

bp = Blueprint("appliances", __name__, url_prefix="/api/appliances")


def _validate_payload(data, partial=False):
    errors = []

    if not partial or "name" in data:
        if not data.get("name"):
            errors.append("name is required")

    if not partial or "wattage" in data:
        try:
            float(data.get("wattage"))
        except (TypeError, ValueError):
            errors.append("wattage must be a number")

    if "priority" in data and data["priority"] not in PRIORITY_LEVELS:
        errors.append(f"priority must be one of {PRIORITY_LEVELS}")

    return errors


@bp.get("")
def list_appliances():
    appliances = Appliance.query.order_by(Appliance.id.asc()).all()
    return jsonify([a.to_dict() for a in appliances])


@bp.post("")
def create_appliance():
    data = request.get_json(silent=True) or {}
    errors = _validate_payload(data)
    if errors:
        return jsonify({"error": "; ".join(errors)}), 400

    appliance = Appliance(
        name=data["name"],
        room=data.get("room"),
        wattage=float(data["wattage"]),
        priority=data.get("priority", "medium"),
        is_on=bool(data.get("is_on", True)),
    )
    db.session.add(appliance)
    db.session.commit()
    return jsonify(appliance.to_dict()), 201


@bp.put("/<int:appliance_id>")
def update_appliance(appliance_id):
    appliance = Appliance.query.get_or_404(appliance_id)
    data = request.get_json(silent=True) or {}
    errors = _validate_payload(data, partial=True)
    if errors:
        return jsonify({"error": "; ".join(errors)}), 400

    for field in ("name", "room", "priority"):
        if field in data:
            setattr(appliance, field, data[field])
    if "wattage" in data:
        appliance.wattage = float(data["wattage"])
    if "is_on" in data:
        appliance.is_on = bool(data["is_on"])

    db.session.commit()
    return jsonify(appliance.to_dict())


@bp.patch("/<int:appliance_id>/toggle")
def toggle_appliance(appliance_id):
    appliance = Appliance.query.get_or_404(appliance_id)
    appliance.is_on = not appliance.is_on
    db.session.commit()
    return jsonify(appliance.to_dict())


@bp.delete("/<int:appliance_id>")
def delete_appliance(appliance_id):
    appliance = Appliance.query.get_or_404(appliance_id)
    db.session.delete(appliance)
    db.session.commit()
    return "", 204

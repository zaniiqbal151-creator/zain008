"""
Minimal optional auth scaffold (per spec: "basic auth optional for now").
Issues a signed token on login; no other endpoint currently requires it,
but the token can be validated with verify_token() if/when routes need to
be protected.
"""

from flask import Blueprint, current_app, jsonify, request
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from extensions import db
from models import User

bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def _serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="smart-meter-auth")


def verify_token(token, max_age_seconds=60 * 60 * 24 * 7):
    try:
        data = _serializer().loads(token, max_age=max_age_seconds)
        return data.get("user_id")
    except (BadSignature, SignatureExpired):
        return None


@bp.post("/register")
def register():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    if not username or not password:
        return jsonify({"error": "username and password are required"}), 400
    if User.query.filter_by(username=username).first():
        return jsonify({"error": "username already taken"}), 409

    user = User(username=username)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    return jsonify(user.to_dict()), 201


@bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    username = data.get("username") or ""
    password = data.get("password") or ""

    user = User.query.filter_by(username=username).first()
    if not user or not user.check_password(password):
        return jsonify({"error": "invalid credentials"}), 401

    token = _serializer().dumps({"user_id": user.id})
    return jsonify({"token": token, "user": user.to_dict()})

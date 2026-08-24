from datetime import datetime, timezone

from werkzeug.security import check_password_hash, generate_password_hash

from extensions import db

PRIORITY_LEVELS = ("essential", "high", "medium", "low")
# Order in which appliances get shed first when load must be reduced
PRIORITY_SHED_ORDER = ("low", "medium", "high", "essential")


def utcnow():
    return datetime.now(timezone.utc)


class SensorReading(db.Model):
    __tablename__ = "sensor_readings"

    id = db.Column(db.Integer, primary_key=True)
    timestamp = db.Column(db.DateTime, default=utcnow, nullable=False, index=True)
    voltage = db.Column(db.Float, nullable=False)
    current = db.Column(db.Float, nullable=False)
    watts = db.Column(db.Float, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat(),
            "voltage": self.voltage,
            "current": self.current,
            "watts": self.watts,
        }


class Appliance(db.Model):
    __tablename__ = "appliances"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    room = db.Column(db.String(120), nullable=True)
    wattage = db.Column(db.Float, nullable=False)
    priority = db.Column(db.String(20), nullable=False, default="medium")
    is_on = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "room": self.room,
            "wattage": self.wattage,
            "priority": self.priority,
            "is_on": self.is_on,
        }


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    def set_password(self, password: str):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {"id": self.id, "username": self.username}

"""Seeds a few example appliances so the dashboard has something to show on first run."""

from app import create_app
from extensions import db
from models import Appliance

SAMPLE_APPLIANCES = [
    {"name": "Refrigerator", "room": "Kitchen", "wattage": 150, "priority": "essential", "is_on": True},
    {"name": "WiFi Router", "room": "Living Room", "wattage": 15, "priority": "essential", "is_on": True},
    {"name": "Air Conditioner", "room": "Bedroom", "wattage": 1500, "priority": "low", "is_on": True},
    {"name": "Water Heater", "room": "Bathroom", "wattage": 2000, "priority": "medium", "is_on": True},
    {"name": "Washing Machine", "room": "Laundry", "wattage": 500, "priority": "low", "is_on": False},
    {"name": "LED Lights (living room)", "room": "Living Room", "wattage": 40, "priority": "high", "is_on": True},
    {"name": "Television", "room": "Living Room", "wattage": 120, "priority": "medium", "is_on": True},
    {"name": "Microwave", "room": "Kitchen", "wattage": 1100, "priority": "low", "is_on": False},
]

if __name__ == "__main__":
    app = create_app()
    with app.app_context():
        if Appliance.query.count() > 0:
            print("Appliances already seeded, skipping.")
        else:
            for data in SAMPLE_APPLIANCES:
                db.session.add(Appliance(**data))
            db.session.commit()
            print(f"Seeded {len(SAMPLE_APPLIANCES)} appliances.")

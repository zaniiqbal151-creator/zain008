"""
ESP32 simulator / mock mode.

Posts synthetic sensor readings to the Flask API exactly like the real
ESP32 firmware would (see firmware/smart_meter_esp32.ino), so the backend
and frontend can be developed and demoed without real hardware.

Usage:
    python simulator.py live                 # post one reading every 3s, forever
    python simulator.py live --interval 5
    python simulator.py backfill --days 45   # backfill 45 days of hourly history
                                              # (useful so charts / ML predictions
                                              # have real data immediately)
"""

import argparse
import random
import time
from datetime import datetime, timedelta, timezone

import requests

BASE_URL = "http://127.0.0.1:5000"
NOMINAL_VOLTAGE = 230.0
BASELINE_WATTS = 180.0  # always-on loads: fridge, router, standby devices


def _current_on_appliance_watts(base_url):
    try:
        resp = requests.get(f"{base_url}/api/appliances", timeout=5)
        resp.raise_for_status()
        appliances = resp.json()
        return sum(a["wattage"] for a in appliances if a["is_on"])
    except requests.RequestException:
        return 0.0


def _synthetic_reading(base_load_watts, hour_of_day):
    # Gentle daily load curve: low overnight, peaks morning + evening
    daily_curve = 1.0 + 0.5 * max(0, 1 - abs(hour_of_day - 8) / 4) + 0.7 * max(
        0, 1 - abs(hour_of_day - 20) / 4
    )
    watts = (BASELINE_WATTS + base_load_watts) * daily_curve
    watts *= random.uniform(0.92, 1.08)
    voltage = NOMINAL_VOLTAGE + random.uniform(-3, 3)
    current = watts / voltage
    return round(voltage, 2), round(current, 3), round(watts, 2)


def post_reading(base_url, voltage, current, watts, timestamp=None):
    payload = {"voltage": voltage, "current": current, "watts": watts}
    if timestamp is not None:
        payload["timestamp"] = timestamp.isoformat()
    resp = requests.post(f"{base_url}/api/readings", json=payload, timeout=5)
    resp.raise_for_status()
    return resp.json()


def run_live(base_url, interval):
    print(f"Simulating live ESP32 readings -> {base_url}/api/readings every {interval}s (Ctrl+C to stop)")
    while True:
        base_load = _current_on_appliance_watts(base_url)
        now = datetime.now(timezone.utc)
        voltage, current, watts = _synthetic_reading(base_load, now.hour)
        try:
            reading = post_reading(base_url, voltage, current, watts)
            print(f"  {reading['timestamp']}  {watts:7.1f} W  {voltage:6.1f} V  {current:5.2f} A")
        except requests.RequestException as exc:
            print(f"  ! failed to post reading: {exc}")
        time.sleep(interval)


def run_backfill(base_url, days, readings_per_day=24):
    print(f"Backfilling {days} days of history ({readings_per_day} readings/day) -> {base_url}/api/readings")
    now = datetime.now(timezone.utc)
    start = now - timedelta(days=days)
    total = 0
    t = start
    step = timedelta(hours=24 / readings_per_day)
    while t <= now:
        voltage, current, watts = _synthetic_reading(0.0, t.hour)
        try:
            post_reading(base_url, voltage, current, watts, timestamp=t)
            total += 1
        except requests.RequestException as exc:
            print(f"  ! failed to post reading at {t}: {exc}")
        t += step
    print(f"Backfilled {total} readings.")


def main():
    parser = argparse.ArgumentParser(description="Smart meter ESP32 simulator")
    parser.add_argument("mode", choices=["live", "backfill"])
    parser.add_argument("--url", default=BASE_URL, help="Backend base URL")
    parser.add_argument("--interval", type=float, default=3.0, help="Seconds between readings (live mode)")
    parser.add_argument("--days", type=int, default=45, help="Days of history to backfill (backfill mode)")
    args = parser.parse_args()

    if args.mode == "live":
        run_live(args.url, args.interval)
    else:
        run_backfill(args.url, args.days)


if __name__ == "__main__":
    main()

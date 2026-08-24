# Firmware — ESP32 Smart Meter

Reads live current draw with an ACS712 sensor, combines it with a
calibrated voltage reference, and POSTs `{voltage, current, watts}` readings
to the Flask backend every few seconds — exactly the same payload shape the
backend's simulator (`backend/simulator.py`) sends, so the rest of the
system can't tell the difference between real hardware and the simulator.

## Bill of materials

- ESP32 dev board (any variant with WiFi + at least one ADC1 pin free)
- ACS712 current sensor breakout (5A / 20A / 30A variant — pick based on
  your expected load; the firmware defaults to the 20A variant's 100mV/A
  sensitivity, see `ACS712_MV_PER_AMP` in the .ino)
- 2 resistors for a voltage divider (e.g. 10kΩ + 20kΩ) to safely scale the
  ACS712's 5V-referenced output down to the ESP32's 3.3V ADC range
- Breadboard + jumper wires
- (Optional) an LED for a WiFi-status indicator if your board doesn't have
  one on GPIO2

## Wiring

```
ACS712 module          ESP32 devkit
-----------------      ------------------------------------------------
VCC              -->   5V (VIN)
GND              -->   GND (shared with ESP32 GND)
OUT              -->   [10k resistor] --> GPIO34 (ADC1_CH6)
                        GPIO34 also --> [20k resistor] --> GND
```

That resistor pair forms a voltage divider: `GPIO34 voltage = ACS712_OUT × (20k / (10k + 20k)) = ACS712_OUT × 0.667`,
i.e. it scales the ACS712's ~0-5V swing down to a safe ~0-3.3V. The
firmware undoes this scaling in software via `ADC_DIVIDER_RATIO` — if you
use different resistor values, update that constant to match
(`ADC_DIVIDER_RATIO = (R1 + R2) / R2`).

**Current clamp/sensing hole:** route ONE of the two wires feeding the
appliance/circuit being monitored (live OR neutral, never both, and never
both wires of a single cable) through the ACS712's sensing aperture.

**Safety:** mains AC wiring is dangerous. If you're not confident working
with it, monitor a low-voltage DC load while developing, or use `MOCK_MODE`
(see below) to validate the WiFi + backend pipeline with no sensor wired up
at all.

**Voltage:** this build does not tap mains voltage directly — it uses a
calibrated `NOMINAL_VOLTAGE` constant in the firmware (see spec: "current
sensor + voltage reference"), which avoids extra isolation hardware for a
first build. Measure your actual mains supply with a multimeter and set
`NOMINAL_VOLTAGE` to match. To add real AC voltage sensing later, wire a
ZMPT101B module's output to a second ADC pin (e.g. GPIO35) and sample it
the same way `readRmsCurrent()` samples current — see the comment above
`readVoltage()` in the .ino.

## Flashing

1. Install the [Arduino IDE](https://www.arduino.cc/en/software) (or use
   PlatformIO / VS Code).
2. Add ESP32 board support: File → Preferences → "Additional Boards Manager
   URLs" → add `https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json`,
   then Tools → Board → Boards Manager → install "esp32" by Espressif.
3. Open `smart_meter_esp32.ino`.
4. Edit the configuration block at the top of the file:
   - `WIFI_SSID` / `WIFI_PASSWORD`
   - `API_BASE_URL` — your PC's LAN IP where the Flask backend is running,
     e.g. `http://192.168.1.50:5000` (find your IP with `ipconfig` on
     Windows or `ifconfig`/`ip a` on macOS/Linux; **not** `localhost` — that
     would mean the ESP32 itself)
   - `NOMINAL_VOLTAGE`, `ACS712_MV_PER_AMP`, `ADC_DIVIDER_RATIO` per your
     hardware
5. Tools → Board → select your ESP32 board variant.
6. Tools → Port → select the ESP32's serial port.
7. Click Upload.
8. Open the Serial Monitor (115200 baud) to see connection status and each
   reading as it's posted.

Make sure your ESP32 and the machine running the Flask backend are on the
**same WiFi network**, and that the backend is reachable at `API_BASE_URL`
(run `curl http://<your-ip>:5000/api/health` from another device on the
network to confirm).

## Testing without hardware

Set `#define USE_MOCK_SENSOR true` near the top of the .ino to make the
ESP32 itself generate synthetic current readings instead of reading the
ACS712 — useful for testing the WiFi + HTTP POST pipeline with no sensors
wired up.

To test the backend and frontend with **no ESP32 at all**, use the Python
simulator instead:

```bash
cd backend
python simulator.py live         # posts one reading every few seconds, forever
python simulator.py backfill --days 45   # backfills history for charts/ML
```

See the top-level `README.md` for the full run instructions.

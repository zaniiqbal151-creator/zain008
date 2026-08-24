/*
 * Smart Energy Meter — ESP32 firmware
 * ------------------------------------
 * Reads instantaneous current (ACS712 Hall-effect sensor) on an analog pin,
 * combines it with a calibrated mains voltage reference, computes real
 * power (W), and POSTs {timestamp, voltage, current, watts} as JSON to the
 * Flask backend's /api/readings endpoint every POST_INTERVAL_MS.
 *
 * WIRING
 * ------
 *   ACS712 module          ESP32 devkit
 *   -----------------      ------------------------------------------------
 *   VCC              -->   5V (VIN)
 *   GND              -->   GND (shared with ESP32 GND)
 *   OUT              -->   voltage divider (see note) --> GPIO34 (ADC1_CH6)
 *
 *   IMPORTANT — ACS712 is a 5V sensor, its OUT pin swings ~0-5V around a
 *   2.5V midpoint, but the ESP32's ADC max input is 3.3V. Protect the ADC
 *   pin with a simple resistor divider before GPIO34, e.g.:
 *       ACS712 OUT --[10k]-- GPIO34 --[20k]-- GND
 *   (divides the signal by ~1.5x -> ~3.3V max, safely inside ESP32 ADC
 *   range). Update ADC_DIVIDER_RATIO below to match whatever divider you
 *   actually build.
 *
 *   Current clamp/wire under test: pass ONE of the two mains wires (live
 *   OR neutral, not both) feeding the appliance/circuit you're monitoring
 *   through the ACS712's sensing hole.
 *
 *   Mains AC line current is dangerous. If you are not confident working
 *   with mains wiring, monitor a low-voltage DC load for development, or
 *   use MOCK_MODE (below) to test everything except real current sensing.
 *
 *   VOLTAGE — this build uses a calibrated NOMINAL_VOLTAGE constant as the
 *   "voltage reference" (see project spec) rather than tapping mains
 *   voltage directly, which needs extra isolation hardware (e.g. a
 *   ZMPT101B AC voltage sensor module) and is out of scope for a first
 *   build. To add real voltage sensing later: wire a ZMPT101B's OUT to
 *   another ADC pin (e.g. GPIO35 / ADC1_CH7), sample it the same way
 *   readRmsCurrent() samples current, and replace readVoltage() below.
 *
 *   Status LED (optional) --> GPIO2 (many ESP32 devkits have one built in)
 *
 * MOCK MODE
 * ---------
 * Set USE_MOCK_SENSOR to true to generate synthetic readings on-device
 * (useful for testing WiFi + the HTTP POST pipeline with no sensors
 * wired up at all). For testing the BACKEND/FRONTEND without any ESP32
 * hardware, use backend/simulator.py instead — see the top-level README.
 */

#include <WiFi.h>
#include <HTTPClient.h>

// ---------------------------------------------------------------------
// Configuration — edit these for your setup
// ---------------------------------------------------------------------
const char* WIFI_SSID     = "YOUR_WIFI_SSID";
const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";

// Backend base URL. If the ESP32 and your Flask server are on the same
// WiFi network, use your PC's LAN IP (find it with `ipconfig`/`ifconfig`),
// e.g. "http://192.168.1.50:5000". "localhost" will NOT work here — that
// would mean the ESP32 itself, not your PC.
const char* API_BASE_URL = "http://192.168.1.50:5000";
const char* READINGS_ENDPOINT = "/api/readings";

const unsigned long POST_INTERVAL_MS = 5000; // "every few seconds" per spec
const unsigned long WIFI_RETRY_MS    = 5000;

#define USE_MOCK_SENSOR false // true = fake readings, no sensor hardware needed

// --- Current sensing (ACS712) ---
const int   CURRENT_ADC_PIN      = 34;   // GPIO34 = ADC1_CH6
const float ADC_VREF             = 3.3f;
const int   ADC_RESOLUTION       = 4095; // 12-bit ADC
const float ADC_DIVIDER_RATIO    = 1.5f; // matches the 10k/20k divider in the wiring note above
const float ACS712_MV_PER_AMP    = 100.0f;  // 100 mV/A for the ACS712-20A variant (185 for 5A, 66 for 30A)
const float ACS712_ZERO_OFFSET_V = 2.5f;    // ACS712 output at 0 A, before the divider
const unsigned long SAMPLE_WINDOW_MS = 200; // ~10 cycles at 50Hz mains, for a stable RMS estimate

// --- Voltage reference ---
// Calibrate this to your actual mains supply (measure with a multimeter).
const float NOMINAL_VOLTAGE = 230.0f;

const int STATUS_LED_PIN = 2;

// ---------------------------------------------------------------------

unsigned long lastPostAt = 0;

void setup() {
  Serial.begin(115200);
  pinMode(STATUS_LED_PIN, OUTPUT);
  analogReadResolution(12);
  analogSetPinAttenuation(CURRENT_ADC_PIN, ADC_11db); // full 0-3.3V range

  connectWiFi();
}

void loop() {
  if (WiFi.status() != WL_CONNECTED) {
    connectWiFi();
  }

  unsigned long now = millis();
  if (now - lastPostAt >= POST_INTERVAL_MS) {
    lastPostAt = now;

    float current = USE_MOCK_SENSOR ? mockCurrent() : readRmsCurrent();
    float voltage = readVoltage();
    float watts = voltage * current;

    Serial.printf("V=%.2f  I=%.3f  P=%.2f W\n", voltage, current, watts);
    postReading(voltage, current, watts);
  }
}

// ---------------------------------------------------------------------
// Sensing
// ---------------------------------------------------------------------

// Samples the ACS712 output for SAMPLE_WINDOW_MS and returns the RMS
// current in Amps. Sampling (rather than a single analogRead) is
// necessary because mains current is AC — a single sample could catch
// the waveform at any point, including near zero-crossing.
float readRmsCurrent() {
  unsigned long start = millis();
  double sumSquares = 0.0;
  unsigned long sampleCount = 0;

  while (millis() - start < SAMPLE_WINDOW_MS) {
    int raw = analogRead(CURRENT_ADC_PIN);
    float adcVoltage = (raw / (float)ADC_RESOLUTION) * ADC_VREF;
    float sensorVoltage = adcVoltage * ADC_DIVIDER_RATIO; // undo the divider
    float instantAmps = (sensorVoltage - ACS712_ZERO_OFFSET_V) / (ACS712_MV_PER_AMP / 1000.0f);

    sumSquares += (double)instantAmps * (double)instantAmps;
    sampleCount++;
  }

  if (sampleCount == 0) return 0.0f;
  float rms = sqrt(sumSquares / sampleCount);

  // Sensor noise floor: treat tiny readings as zero rather than reporting
  // a phantom load when nothing is connected.
  return (rms < 0.05f) ? 0.0f : rms;
}

float readVoltage() {
  return NOMINAL_VOLTAGE;
}

float mockCurrent() {
  // Gentle synthetic load between ~0.3A and ~1.2A for pipeline testing.
  float t = millis() / 1000.0f;
  return 0.75f + 0.45f * sin(t / 20.0f);
}

// ---------------------------------------------------------------------
// Networking
// ---------------------------------------------------------------------

void connectWiFi() {
  Serial.printf("Connecting to WiFi \"%s\"...\n", WIFI_SSID);
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  unsigned long start = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - start < 20000) {
    digitalWrite(STATUS_LED_PIN, !digitalRead(STATUS_LED_PIN));
    delay(250);
    Serial.print(".");
  }

  if (WiFi.status() == WL_CONNECTED) {
    Serial.printf("\nConnected. IP: %s\n", WiFi.localIP().toString().c_str());
    digitalWrite(STATUS_LED_PIN, HIGH);
  } else {
    Serial.println("\nWiFi connect failed, will retry in loop().");
    digitalWrite(STATUS_LED_PIN, LOW);
  }
}

void postReading(float voltage, float current, float watts) {
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("Skipping POST: WiFi not connected.");
    return;
  }

  HTTPClient http;
  String url = String(API_BASE_URL) + String(READINGS_ENDPOINT);
  http.begin(url);
  http.addHeader("Content-Type", "application/json");

  char payload[160];
  snprintf(payload, sizeof(payload),
           "{\"voltage\":%.2f,\"current\":%.3f,\"watts\":%.2f}",
           voltage, current, watts);

  int statusCode = http.POST((uint8_t*)payload, strlen(payload));
  if (statusCode > 0) {
    Serial.printf("POST -> %d\n", statusCode);
  } else {
    Serial.printf("POST failed: %s\n", http.errorToString(statusCode).c_str());
  }
  http.end();
}

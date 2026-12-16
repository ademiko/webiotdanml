// =====================================================================
//  Robot Asisten Meja (Kubo) - Firmware Arduino IDE (ESP32 / ESP32-S3)
//  Disesuaikan dari struktur robot_meja.ino agar langsung terhubung ke
//  backend Flask (HTTP REST) tanpa memerlukan broker MQTT.
//
//  Aturan emas: JANGAN pakai delay() panjang di loop().
// =====================================================================

#include <Wire.h>
#include <DHT.h>
#include <BH1750.h>
#include <RTClib.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

#include "config.h"
#include "net_http.h"

DHT dht(PIN_DHT, DHT_TYPE);
BH1750 lightMeter;
RTC_DS3231 rtc;
Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, -1);

bool hasBH1750 = false;
bool hasRTC = false;
bool hasOLED = false;

bool stateLampu = false;
bool stateKipas = false;
String currentEyes = "■ ■";
String currentText = "Booting...";

unsigned long lastSensorMs = 0;
unsigned long lastActuatorMs = 0;
unsigned long lastButtonMs = 0;
bool lastButtonState = HIGH;

void setRelay(int pin, bool on) {
  if (RELAY_ACTIVE_LOW) {
    digitalWrite(pin, on ? LOW : HIGH);
  } else {
    digitalWrite(pin, on ? HIGH : LOW);
  }
}

void drawOledFace(const String& eyes, const String& subtitle) {
  if (!hasOLED) return;
  display.clearDisplay();
  display.drawRoundRect(8, 4, 112, 42, 6, SSD1306_WHITE);

  display.setTextSize(2);
  display.setTextColor(SSD1306_WHITE);
  int16_t x1, y1;
  uint16_t w, h;
  display.getTextBounds(eyes, 0, 0, &x1, &y1, &w, &h);
  display.setCursor((SCREEN_WIDTH - w) / 2, 18);
  display.println(eyes);

  display.setTextSize(1);
  display.setCursor(4, 52);
  display.println(subtitle.substring(0, 21));
  display.display();
}

void updateButton() {
  bool reading = digitalRead(PIN_BUTTON);
  if (reading == LOW && lastButtonState == HIGH && (millis() - lastButtonMs) > 250) {
    lastButtonMs = millis();
    Serial.println("[btn] Tombol ditekan -> toggle lampu");
    stateLampu = !stateLampu;
    setRelay(PIN_RELAY_LAMPU, stateLampu);
    NetHTTP::toggleLamp();
  }
  lastButtonState = reading;
}

void updateSensorsAndTelemetry() {
  unsigned long now = millis();
  if (lastSensorMs != 0 && (now - lastSensorMs) < SENSOR_INTERVAL_MS) return;
  lastSensorMs = now;

  float suhu = dht.readTemperature();
  float kelembapan = dht.readHumidity();
  if (isnan(suhu) || isnan(kelembapan)) {
    Serial.println("[sensor] Gagal membaca DHT22");
    return;
  }

  float cahaya = hasBH1750 ? lightMeter.readLightLevel() : 0.0;
  if (cahaya < 0) cahaya = 0.0;
  bool gerak = digitalRead(PIN_PIR) == HIGH;

  NetHTTP::postSensor(suhu, kelembapan, cahaya, gerak);
}

void updateActuatorsAndUI() {
  unsigned long now = millis();
  if (lastActuatorMs != 0 && (now - lastActuatorMs) < ACTUATOR_INTERVAL_MS) return;
  lastActuatorMs = now;

  if (NetHTTP::fetchActuators(stateLampu, stateKipas)) {
    setRelay(PIN_RELAY_LAMPU, stateLampu);
    setRelay(PIN_RELAY_KIPAS, stateKipas);
  }

  if (NetHTTP::fetchRobotFace(currentEyes, currentText)) {
    drawOledFace(currentEyes, currentText);
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_STATUS_LED, OUTPUT);

  // Pertama: pastikan relay OFF
  pinMode(PIN_RELAY_LAMPU, OUTPUT);
  pinMode(PIN_RELAY_KIPAS, OUTPUT);
  setRelay(PIN_RELAY_LAMPU, false);
  setRelay(PIN_RELAY_KIPAS, false);

  pinMode(PIN_PIR, INPUT);
  pinMode(PIN_BUTTON, INPUT_PULLUP);

  Wire.begin(PIN_I2C_SDA, PIN_I2C_SCL);
  Wire.setClock(400000);

  hasOLED = display.begin(SSD1306_SWITCHCAPVCC, OLED_ADDR);
  if (hasOLED) {
    drawOledFace("■ ■", "Booting...");
  }

  hasRTC = rtc.begin();
  hasBH1750 = lightMeter.begin(BH1750::CONTINUOUS_HIGH_RES_MODE);
  dht.begin();

  NetHTTP::connectWiFiNonBlocking();

  Serial.printf("[boot] RTC: %s | BH1750: %s | OLED: %s\n",
                hasRTC ? "ok" : "TIDAK TERDETEKSI",
                hasBH1750 ? "ok" : "TIDAK TERDETEKSI",
                hasOLED ? "ok" : "TIDAK TERDETEKSI");
  digitalWrite(PIN_STATUS_LED, HIGH);
}

void loop() {
  NetHTTP::connectWiFiNonBlocking();
  updateButton();
  updateSensorsAndTelemetry();
  updateActuatorsAndUI();
  delay(2);  // beri napas ke FreeRTOS
}

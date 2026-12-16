/*
 * Firmware Robot Asisten Meja (Kubo) - ESP32-S3 (Arduino IDE)
 *
 * Perangkat keras:
 * - ESP32-S3
 * - DHT22 (Suhu & Kelembapan)
 * - BH1750 (Cahaya lux via I2C)
 * - PIR (Sensor gerak)
 * - RTC DS3231 (Waktu lokal via I2C)
 * - OLED SSD1306 128x64 (Ekspresi wajah Kubo via I2C)
 * - Relay 2-Channel (Lampu & Kipas 5V/12V)
 * - Tombol fisik (toggle lampu manual)
 */

#include <WiFi.h>
#include <HTTPClient.h>
#include <Wire.h>
#include <ArduinoJson.h>
#include <DHT.h>
#include <BH1750.h>
#include <RTClib.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

#include "config.h"

DHT dht(PIN_DHT, DHT_TYPE);
BH1750 lightMeter;
RTC_DS3231 rtc;
Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, -1);

bool hasBH1750 = false;
bool hasRTC = false;
bool hasOLED = false;

unsigned long lastSensorMs = 0;
unsigned long lastActuatorMs = 0;
unsigned long lastButtonMs = 0;
bool lastButtonState = HIGH;

String currentEyes = "■ ■";
String currentStatusText = "Siap menemani";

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

  // Bingkai wajah balok Kubo
  display.drawRoundRect(8, 4, 112, 42, 6, SSD1306_WHITE);

  // Mata besar di tengah
  display.setTextSize(2);
  display.setTextColor(SSD1306_WHITE);
  int16_t x1, y1;
  uint16_t w, h;
  display.getTextBounds(eyes, 0, 0, &x1, &y1, &w, &h);
  display.setCursor((SCREEN_WIDTH - w) / 2, 18);
  display.println(eyes);

  // Teks status di bawah
  display.setTextSize(1);
  display.setCursor(4, 52);
  display.println(subtitle.substring(0, 21));
  display.display();
}

void connectWiFi() {
  if (WiFi.status() == WL_CONNECTED) return;

  Serial.print("Menghubungkan ke WiFi ");
  Serial.println(WIFI_SSID);
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  int tries = 0;
  while (WiFi.status() != WL_CONNECTED && tries < 20) {
    delay(500);
    Serial.print(".");
    tries++;
  }
  Serial.println();

  if (WiFi.status() == WL_CONNECTED) {
    Serial.print("WiFi terhubung, IP: ");
    Serial.println(WiFi.localIP());
    drawOledFace("^ ^", "WiFi terhubung");
  } else {
    Serial.println("Gagal terhubung ke WiFi, lanjut mode offline.");
    drawOledFace("o o", "Mode offline");
  }
}

void sendSensorData() {
  if (WiFi.status() != WL_CONNECTED) return;

  float suhu = dht.readTemperature();
  float kelembapan = dht.readHumidity();
  if (isnan(suhu) || isnan(kelembapan)) {
    Serial.println("Gagal membaca sensor DHT22!");
    return;
  }

  float cahaya = hasBH1750 ? lightMeter.readLightLevel() : 0.0;
  if (cahaya < 0) cahaya = 0.0;

  bool gerak = digitalRead(PIN_PIR) == HIGH;

  JsonDocument doc;
  doc["suhu"] = round(suhu * 10.0) / 10.0;
  doc["kelembapan"] = round(kelembapan * 10.0) / 10.0;
  doc["cahaya"] = round(cahaya * 10.0) / 10.0;
  doc["gerak"] = gerak;

  String body;
  serializeJson(doc, body);

  HTTPClient http;
  String url = String(SERVER_BASE_URL) + "/api/sensor";
  http.begin(url);
  http.addHeader("Content-Type", "application/json");
  int code = http.POST(body);

  if (code > 0) {
    Serial.printf("POST /api/sensor -> %d | Suhu: %.1f C, Lembap: %.1f%%, Cahaya: %.1f lx, Gerak: %d\n",
                  code, suhu, kelembapan, cahaya, gerak ? 1 : 0);
  } else {
    Serial.printf("Error POST /api/sensor: %s\n", http.errorToString(code).c_str());
  }
  http.end();
}

void syncActuatorsAndOled() {
  if (WiFi.status() != WL_CONNECTED) return;

  // 1. Ambil status aktuator (lampu & kipas)
  {
    HTTPClient http;
    http.begin(String(SERVER_BASE_URL) + "/api/aktuator");
    int code = http.GET();
    if (code == 200) {
      JsonDocument doc;
      if (deserializeJson(doc, http.getString()) == DeserializationError::Ok) {
        JsonArray items = doc["items"].as<JsonArray>();
        for (JsonObject item : items) {
          const char* nama = item["nama"];
          bool status = item["status"] | false;
          if (nama && strcmp(nama, "lampu") == 0) {
            setRelay(PIN_RELAY_LAMPU, status);
          } else if (nama && strcmp(nama, "kipas") == 0) {
            setRelay(PIN_RELAY_KIPAS, status);
          }
        }
      }
    }
    http.end();
  }

  // 2. Ambil ekspresi OLED terbaru dari server
  {
    HTTPClient http;
    http.begin(String(SERVER_BASE_URL) + "/api/robot/status");
    int code = http.GET();
    if (code == 200) {
      JsonDocument doc;
      if (deserializeJson(doc, http.getString()) == DeserializationError::Ok) {
        const char* mata = doc["ekspresi"]["mata"];
        const char* teks = doc["ekspresi"]["teks"];
        if (mata) currentEyes = String(mata);
        if (teks) currentStatusText = String(teks);
        drawOledFace(currentEyes, currentStatusText);
      }
    }
    http.end();
  }
}

void handlePhysicalButton() {
  bool reading = digitalRead(PIN_BUTTON);
  if (reading == LOW && lastButtonState == HIGH && (millis() - lastButtonMs) > 250) {
    lastButtonMs = millis();
    Serial.println("Tombol ditekan -> toggle lampu");
    if (WiFi.status() == WL_CONNECTED) {
      HTTPClient http;
      http.begin(String(SERVER_BASE_URL) + "/api/aktuator/lampu/toggle");
      http.POST("");
      http.end();
      syncActuatorsAndOled();
    }
  }
  lastButtonState = reading;
}

void setup() {
  Serial.begin(115200);
  delay(500);
  Serial.println("\n=== Memulai Kubo ESP32-S3 ===");

  pinMode(PIN_PIR, INPUT);
  pinMode(PIN_BUTTON, INPUT_PULLUP);
  pinMode(PIN_RELAY_LAMPU, OUTPUT);
  pinMode(PIN_RELAY_KIPAS, OUTPUT);
  setRelay(PIN_RELAY_LAMPU, false);
  setRelay(PIN_RELAY_KIPAS, false);

  Wire.begin(PIN_I2C_SDA, PIN_I2C_SCL);
  dht.begin();

  hasOLED = display.begin(SSD1306_SWITCHCAPVCC, OLED_ADDR);
  if (hasOLED) {
    drawOledFace("■ ■", "Menghubungkan...");
  } else {
    Serial.println("OLED SSD1306 tidak terdeteksi.");
  }

  hasBH1750 = lightMeter.begin(BH1750::CONTINUOUS_HIGH_RES_MODE);
  if (!hasBH1750) {
    Serial.println("BH1750 tidak terdeteksi, nilai cahaya default 0.");
  }

  hasRTC = rtc.begin();
  if (!hasRTC) {
    Serial.println("RTC DS3231 tidak terdeteksi.");
  }

  connectWiFi();
  sendSensorData();
  syncActuatorsAndOled();
}

void loop() {
  if (WiFi.status() != WL_CONNECTED) {
    connectWiFi();
  }

  handlePhysicalButton();

  unsigned long now = millis();
  if (now - lastSensorMs >= SENSOR_INTERVAL_MS) {
    lastSensorMs = now;
    sendSensorData();
  }

  if (now - lastActuatorMs >= ACTUATOR_INTERVAL_MS) {
    lastActuatorMs = now;
    syncActuatorsAndOled();
  }
}

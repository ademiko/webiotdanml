#ifndef KUBO_NET_HTTP_H
#define KUBO_NET_HTTP_H

#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include "config.h"

namespace NetHTTP {

inline void connectWiFiNonBlocking() {
  if (WiFi.status() == WL_CONNECTED) return;

  static unsigned long lastAttemptMs = 0;
  unsigned long now = millis();
  if (lastAttemptMs != 0 && (now - lastAttemptMs) < 10000UL) return;
  lastAttemptMs = now;

  Serial.printf("[net] Menghubungkan ke WiFi %s...\n", WIFI_SSID);
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
}

inline bool postSensor(float suhu, float kelembapan, float cahaya, bool gerak) {
  if (WiFi.status() != WL_CONNECTED) return false;

  JsonDocument doc;
  doc["suhu"] = round(suhu * 10.0) / 10.0;
  doc["kelembapan"] = round(kelembapan * 10.0) / 10.0;
  doc["cahaya"] = round(cahaya * 10.0) / 10.0;
  doc["gerak"] = gerak;

  String body;
  serializeJson(doc, body);

  HTTPClient http;
  http.begin(String(SERVER_BASE_URL) + "/api/sensor");
  http.addHeader("Content-Type", "application/json");
  int code = http.POST(body);
  http.end();

  Serial.printf("[net] POST /api/sensor -> %d\n", code);
  return code == 200 || code == 201;
}

inline bool fetchActuators(bool& lampuOn, bool& kipasOn) {
  if (WiFi.status() != WL_CONNECTED) return false;

  HTTPClient http;
  http.begin(String(SERVER_BASE_URL) + "/api/aktuator");
  int code = http.GET();
  if (code != 200) {
    http.end();
    return false;
  }

  JsonDocument doc;
  DeserializationError err = deserializeJson(doc, http.getString());
  http.end();
  if (err) return false;

  JsonArray items = doc["items"].as<JsonArray>();
  for (JsonObject item : items) {
    const char* nama = item["nama"];
    bool status = item["status"] | false;
    if (nama && strcmp(nama, "lampu") == 0) lampuOn = status;
    if (nama && strcmp(nama, "kipas") == 0) kipasOn = status;
  }
  return true;
}

inline bool fetchRobotFace(String& eyesOut, String& textOut) {
  if (WiFi.status() != WL_CONNECTED) return false;

  HTTPClient http;
  http.begin(String(SERVER_BASE_URL) + "/api/robot/status");
  int code = http.GET();
  if (code != 200) {
    http.end();
    return false;
  }

  JsonDocument doc;
  DeserializationError err = deserializeJson(doc, http.getString());
  http.end();
  if (err) return false;

  const char* mata = doc["ekspresi"]["mata"];
  const char* teks = doc["ekspresi"]["teks"];
  if (mata) eyesOut = String(mata);
  if (teks) textOut = String(teks);
  return true;
}

inline void toggleLamp() {
  if (WiFi.status() != WL_CONNECTED) return;
  HTTPClient http;
  http.begin(String(SERVER_BASE_URL) + "/api/aktuator/lampu/toggle");
  http.POST("");
  http.end();
}

}  // namespace NetHTTP

#endif

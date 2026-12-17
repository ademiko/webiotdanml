#ifndef KUBO_NET_HTTP_H
#define KUBO_NET_HTTP_H

#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include "config.h"

namespace NetHTTP {

inline void connectWiFiNonBlocking() {
  if (!USE_SERVER) return;
  if (WiFi.status() == WL_CONNECTED) return;

  static unsigned long lastAttemptMs = 0;
  unsigned long now = millis();
  if (lastAttemptMs != 0 && (now - lastAttemptMs) < 10000UL) return;
  lastAttemptMs = now;

  Serial.printf("[net] Menghubungkan ke WiFi %s...\n", WIFI_SSID);
  WiFi.mode(WIFI_STA);
  if (strlen(WIFI_PASSWORD) == 0) {
    WiFi.begin(WIFI_SSID, "", 6);
  } else {
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  }
}

inline int request(const char* method, const String& path, const String& body, String* responseOut) {
  if (!USE_SERVER || WiFi.status() != WL_CONNECTED) return -1;

  HTTPClient http;
  http.setTimeout(1500);
  http.begin(String(SERVER_BASE_URL) + path);
  http.addHeader("Content-Type", "application/json");
  int code = http.sendRequest(method, body);
  if (responseOut && code == 200) {
    *responseOut = http.getString();
  }
  http.end();
  return code;
}

inline bool postSensor(float suhu, float kelembapan, float cahaya, bool gerak) {
  if (!USE_SERVER || WiFi.status() != WL_CONNECTED) return false;

  JsonDocument doc;
  doc["suhu"] = round(suhu * 10.0) / 10.0;
  doc["kelembapan"] = round(kelembapan * 10.0) / 10.0;
  doc["cahaya"] = round(cahaya * 10.0) / 10.0;
  doc["gerak"] = gerak;

  String body;
  serializeJson(doc, body);

  int code = request("POST", "/api/sensor", body, nullptr);
  Serial.printf("[net] POST /api/sensor -> %d\n", code);
  return code == 200 || code == 201;
}

inline bool fetchActuators(bool& lampuOn, bool& kipasOn) {
  String payload;
  if (request("GET", "/api/aktuator", "", &payload) != 200) {
    return false;
  }

  JsonDocument doc;
  if (deserializeJson(doc, payload)) return false;

  JsonArray items = doc["items"].as<JsonArray>();
  for (JsonObject item : items) {
    const char* nama = item["nama"];
    bool status = item["status"] | false;
    if (nama && strcmp(nama, "lampu") == 0) lampuOn = status;
    if (nama && strcmp(nama, "kipas") == 0) kipasOn = status;
  }
  return true;
}

inline bool fetchRobotStatus(String& kondisiOut, String& textOut) {
  String payload;
  if (request("GET", "/api/robot/status", "", &payload) != 200) {
    return false;
  }

  JsonDocument doc;
  if (deserializeJson(doc, payload)) return false;

  kondisiOut = String(doc["ekspresi"]["kondisi"] | "Normal");
  textOut = String(doc["ekspresi"]["teks"] | "Siap menemani");
  return true;
}

inline void toggleLamp() {
  request("POST", "/api/aktuator/lampu/toggle", "", nullptr);
}

}  // namespace NetHTTP

#endif

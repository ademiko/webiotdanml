# Firmware Robot Meja (Arduino IDE)

Folder ini berisi sketch Arduino IDE [robot_meja.ino](file:///D:/Semester5/kelompok2/firmware/robot_meja/robot_meja.ino) yang sudah disesuaikan dengan arsitektur `robot_meja.ino` (non-blocking loop dengan `delay(2)` untuk FreeRTOS) dan langsung terhubung ke backend Flask via HTTP REST (`net_http.h`) tanpa memerlukan broker MQTT.

## 1. Persiapan Arduino IDE

1. Pasang board **esp32 by Espressif Systems** melalui *Boards Manager*, lalu pilih board Anda (**ESP32 Dev Module** atau **ESP32S3 Dev Module**).
2. Pasang library berikut melalui *Library Manager* (`Sketch -> Include Library -> Manage Libraries...`):
   - **ArduinoJson** (oleh Benoit Blanchon)
   - **DHT sensor library** (oleh Adafruit) + **Adafruit Unified Sensor**
   - **BH1750** (oleh Christopher Laws)
   - **RTClib** (oleh Adafruit)
   - **Adafruit SSD1306** & **Adafruit GFX Library**

## 2. Konfigurasi Sebelum Upload

Buka [config.h](file:///D:/Semester5/kelompok2/firmware/robot_meja/config.h) dan sesuaikan:
- `WIFI_SSID` & `WIFI_PASSWORD` sesuai WiFi lokal Anda.
- `SERVER_BASE_URL` menjadi IP laptop yang menjalankan `python -m server.app` (misal `http://192.168.1.10:5000`).
- `PIN_*` jika pin GPIO pada board ESP32 Anda berbeda.

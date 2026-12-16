# Firmware ESP32-S3 (Arduino IDE)

Folder ini berisi sketch Arduino IDE untuk robot **Kubo** di [kubo_esp32s3.ino](file:///D:/Semester5/kelompok2/firmware/kubo_esp32s3/kubo_esp32s3.ino) beserta konfigurasinya di [config.h](file:///D:/Semester5/kelompok2/firmware/kubo_esp32s3/config.h).

## 1. Persiapan Arduino IDE

1. Pasang board **esp32 by Espressif Systems** melalui *Boards Manager*, lalu pilih board **ESP32S3 Dev Module**.
2. Pasang library berikut melalui *Library Manager* (`Sketch -> Include Library -> Manage Libraries...`):
   - **ArduinoJson** (oleh Benoit Blanchon)
   - **DHT sensor library** (oleh Adafruit) + **Adafruit Unified Sensor**
   - **BH1750** (oleh Christopher Laws)
   - **RTClib** (oleh Adafruit)
   - **Adafruit SSD1306** & **Adafruit GFX Library**

## 2. Konfigurasi Sebelum Upload

Buka [config.h](file:///D:/Semester5/kelompok2/firmware/kubo_esp32s3/config.h) dan ubah:
- `WIFI_SSID` & `WIFI_PASSWORD` sesuai WiFi lokal Anda.
- `SERVER_BASE_URL` menjadi IP laptop yang menjalankan `python -m server.app` (misal `http://192.168.1.10:5000`).
- Sesuaikan pin GPIO jika rangkaian Anda berbeda.

## 3. Cara Kerja Singkat

- **Setiap 1 menit**: ESP32-S3 membaca DHT22, BH1750, dan PIR lalu mengirim ke `POST /api/sensor`.
- **Setiap 3 detik**: ESP32-S3 memeriksa `GET /api/aktuator` untuk mengendalikan relay lampu & kipas, serta `GET /api/robot/status` untuk memperbarui ekspresi wajah di layar OLED SSD1306.
- **Tombol fisik**: Menekan tombol di `PIN_BUTTON` langsung memanggil `POST /api/aktuator/lampu/toggle`.

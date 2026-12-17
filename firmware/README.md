# Firmware Robot Meja (ESP32 DevKitC V4 - Wokwi & Arduino IDE)

Folder `robot_meja/` berisi firmware [robot_meja.ino](file:///D:/Semester5/kelompok2/firmware/robot_meja/robot_meja.ino), skema simulasi Wokwi [diagram.json](file:///D:/Semester5/kelompok2/firmware/robot_meja/diagram.json), dan daftar library [libraries.txt](file:///D:/Semester5/kelompok2/firmware/robot_meja/libraries.txt) yang sudah disesuaikan pin-nya dan siap dijalankan.

## 1. Pemetaan Pin (ESP32 DevKitC V4)

| Komponen | Pin ESP32 (GPIO) | Keterangan |
| --- | --- | --- |
| LDR (`ldr:AO`) | `34` | Sensor cahaya analog |
| DHT22 (`dht:SDA`) | `4` | Sensor suhu & kelembapan |
| PIR (`pir:OUT`) | `27` | Sensor gerak |
| Tombol Lampu (`btn1`) | `32` | `INPUT_PULLUP`, toggle lampu |
| Tombol Tunda (`btn2`) | `33` | `INPUT_PULLUP`, tunda buzzer 30 detik |
| I2C SDA (OLED & RTC DS1307) | `21` | OLED `0x3C` & RTC DS1307 |
| I2C SCL (OLED & RTC DS1307) | `22` | OLED `0x3C` & RTC DS1307 |
| Relay Lampu (`r1:IN`) | `25` | Aktif HIGH di Wokwi (`RELAY_ACTIVE_LOW false`) |
| Relay Kipas (`r2:IN`) | `26` | Aktif HIGH di Wokwi (`RELAY_ACTIVE_LOW false`) |
| Buzzer (`buz:2`) | `13` | Pengingat kondisi |

## 2. Cara Menjalankan di Wokwi (VS Code / wokwi.com)

1. Buka folder `firmware/robot_meja/` di Wokwi (sudah ada `robot_meja.ino`, `config.h`, `net_http.h`, `diagram.json`, dan `libraries.txt`).
2. Jika ingin terhubung ke server Flask lokal:
   - Jalankan server Flask di terminal: `python -m server.app`
   - Di [config.h](file:///D:/Semester5/kelompok2/firmware/robot_meja/config.h), pastikan `USE_SERVER true`, `WIFI_SSID "Wokwi-GUEST"`, dan `SERVER_BASE_URL "http://host.wokwi.internal:5000"`.
3. Jika server Flask tidak dijalankan, firmware otomatis masuk mode **lokal** (`otomasiLokal()`) sehingga tetap bisa langsung disimulasikan.

## 3. Cara Menjalankan di Arduino IDE (Hardware Asli)

1. Pasang board **esp32 by Espressif Systems** melalui *Boards Manager*, pilih **ESP32 Dev Module**.
2. Pasang library di [libraries.txt](file:///D:/Semester5/kelompok2/firmware/robot_meja/libraries.txt) melalui *Library Manager*:
   - `ArduinoJson`, `DHT sensor library`, `Adafruit Unified Sensor`, `RTClib`, `Adafruit GFX Library`, `Adafruit SSD1306`.
3. Di [config.h](file:///D:/Semester5/kelompok2/firmware/robot_meja/config.h), ubah `WIFI_SSID`, `WIFI_PASSWORD`, dan `SERVER_BASE_URL` ke IP laptop Anda (misal `http://192.168.1.10:5000`), serta ubah `RELAY_ACTIVE_LOW` ke `true` jika modul relay fisik Anda aktif LOW.

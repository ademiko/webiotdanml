#ifndef KUBO_CONFIG_H
#define KUBO_CONFIG_H

// ==========================================
// 1. Konfigurasi WiFi & Server Flask Kubo
// ==========================================
#define WIFI_SSID       "NAMA_WIFI_ANDA"
#define WIFI_PASSWORD   "PASSWORD_WIFI_ANDA"

// Alamat IP laptop/PC yang menjalankan server Flask (python -m server.app)
// Contoh: "http://192.168.1.10:5000"
#define SERVER_BASE_URL "http://192.168.1.10:5000"

// ==========================================
// 2. Pemetaan Pin ESP32-S3
// ==========================================
#define PIN_DHT         4     // Sensor suhu & kelembapan DHT22
#define DHT_TYPE        DHT22

#define PIN_PIR         5     // Sensor gerak PIR
#define PIN_BUTTON      6     // Tombol fisik (aktif LOW dengan INPUT_PULLUP)

#define PIN_I2C_SDA     8     // I2C untuk BH1750, OLED SSD1306, dan RTC DS3231
#define PIN_I2C_SCL     9

#define PIN_RELAY_LAMPU 10    // Relay channel 1: Lampu meja 5V/12V
#define PIN_RELAY_KIPAS 11    // Relay channel 2: Kipas meja 5V/12V

// Modul relay umumnya aktif LOW (LOW = menyala, HIGH = mati).
// Ubah ke false jika modul relay Anda aktif HIGH.
#define RELAY_ACTIVE_LOW true

// Pin I2S opsional untuk tahap 2 (Mikrofon INMP441 & Speaker MAX98357A)
#define PIN_I2S_MIC_WS  15
#define PIN_I2S_MIC_SCK 16
#define PIN_I2S_MIC_SD  17

#define PIN_I2S_SPK_LRC 38
#define PIN_I2S_SPK_BCLK 39
#define PIN_I2S_SPK_DIN 40

// ==========================================
// 3. Interval Polling & Pengiriman Data
// ==========================================
#define SENSOR_INTERVAL_MS   60000UL  // Kirim data sensor setiap 1 menit
#define ACTUATOR_INTERVAL_MS 3000UL   // Cek perintah relay & OLED setiap 3 detik

// ==========================================
// 4. Konfigurasi OLED SSD1306 (128x64 I2C)
// ==========================================
#define SCREEN_WIDTH    128
#define SCREEN_HEIGHT   64
#define OLED_ADDR       0x3C

#endif

#ifndef KUBO_CONFIG_H
#define KUBO_CONFIG_H

// ==========================================
// 1. Konfigurasi Mode, WiFi & Server Flask
// ==========================================
// true  = hubungkan ke backend Flask (otomatis fallback lokal jika server mati)
// false = simulasi lokal mandiri tanpa WiFi/server
#define USE_SERVER      true

// Untuk simulasi Wokwi gunakan "Wokwi-GUEST" dan password ""
// Untuk hardware ESP32 fisik, ganti dengan WiFi lokal Anda
#define WIFI_SSID       "SENTANA"
#define WIFI_PASSWORD   "Anjani anak sholehah"

// Untuk Wokwi + Flask di laptop yang sama: "http://host.wokwi.internal:5000"
// Untuk hardware ESP32 fisik: ganti dengan IP laptop, misal "http://192.168.1.10:5000"
#define SERVER_BASE_URL "http://192.168.100.88:5050"

// ==========================================
// 2. Pemetaan Pin ESP32 DevKitC V4 (sesuai diagram.json)
// ==========================================
#define PIN_LDR          34    // Sensor cahaya LDR (AO)
#define PIN_DHT          4     // Sensor suhu & kelembapan DHT22
#define DHT_TYPE         DHT22

#define PIN_PIR          27    // Sensor gerak PIR
#define PIN_BTN_LAMPU    32    // Tombol fisik 1: toggle lampu (INPUT_PULLUP)
#define PIN_BTN_TUNDA    33    // Tombol fisik 2: tunda pengingat/buzzer (INPUT_PULLUP)

#define PIN_I2C_SDA      21    // I2C SDA untuk OLED SSD1306 & RTC DS1307
#define PIN_I2C_SCL      22    // I2C SCL untuk OLED SSD1306 & RTC DS1307

#define PIN_RELAY_LAMPU  25    // Relay 1: Lampu meja
#define PIN_RELAY_KIPAS  26    // Relay 2: Kipas meja
#define PIN_BUZZER       13    // Buzzer pengingat

// Pin Audio I2S (sesuai diagram.json)
#define PIN_I2S_MIC_SCK  14    // INMP441 SCK / BCLK
#define PIN_I2S_MIC_WS   16    // INMP441 WS / LRCK
#define PIN_I2S_MIC_SD   35    // INMP441 SD (DOUT)

#define PIN_I2S_AMP_BCLK 18    // MAX98357A BCLK
#define PIN_I2S_AMP_LRC  19    // MAX98357A LRC
#define PIN_I2S_AMP_DIN  23    // MAX98357A DIN

#define VOICE_SAMPLE_RATE 16000
#define VOICE_RECORD_SEC  3    // Durasi rekam perintah suara (detik)

// Modul relay fisik umumnya aktif LOW (true).
// Ubah ke false jika memakai simulasi Wokwi atau modul relay aktif HIGH.
#define RELAY_ACTIVE_LOW true

// ==========================================
// 3. Parameter Otomasi Lokal & Interval
// ==========================================
#define BATAS_SUHU_C       30.0f
#define JAM_TIDUR          22
#define MENIT_TIDUR        30

#define SENSOR_INTERVAL_MS   10000UL  // Kirim data sensor setiap 10 detik (demo)
#define ACTUATOR_INTERVAL_MS 3000UL   // Sinkron aktuator & status setiap 3 detik
#define UI_INTERVAL_MS       1000UL   // Refresh OLED & otomasi setiap 1 detik
#define JEDA_GERAK_MS        15000UL  // Lampu mati otomatis setelah 15 detik tanpa gerak
#define TUNDA_PENGINGAT_MS   30000UL  // Snooze buzzer selama 30 detik
#define BUZZER_INTERVAL_MS   5000UL   // Bunyi pengingat setiap 5 detik

// ==========================================
// 4. Konfigurasi OLED SSD1306 (128x64 I2C)
// ==========================================
#define SCREEN_WIDTH    128
#define SCREEN_HEIGHT   64
#define OLED_ADDR       0x3C

#endif

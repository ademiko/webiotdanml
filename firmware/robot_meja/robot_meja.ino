// =====================================================================
//  Robot Asisten Meja (Kubo) - ESP32 DevKitC V4 (Wokwi & Hardware)
//  Mendukung mode online (Flask HTTP REST) dan fallback otomasi lokal.
// =====================================================================

#include <Wire.h>
#include <DHT.h>
#include <RTClib.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <math.h>

#include "config.h"
#include "net_http.h"
#include "audio_i2s.h"

DHT dht(PIN_DHT, DHT_TYPE);
RTC_DS1307 rtc;
Adafruit_SSD1306 oled(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, -1);

float suhu = 0.0f;
float lembap = 0.0f;
float lux = 0.0f;

bool lampu = false;
bool kipas = false;
bool lampuManual = false;
bool serverOk = false;
bool adaRtc = false;
bool adaOled = false;
bool pernahGerak = false;

String kondisi = "Normal";
String teks = "Siap menemani";
unsigned long gerakTerakhir = 0;
unsigned long tundaSampai = 0;

bool tekan(int pin, bool& sebelum, unsigned long& waktu) {
  bool s = digitalRead(pin);
  bool hasil = (s == LOW && sebelum == HIGH && (millis() - waktu) > 250UL);
  if (hasil) waktu = millis();
  sebelum = s;
  return hasil;
}

void setRelay(int pin, bool on) {
  if (RELAY_ACTIVE_LOW) {
    digitalWrite(pin, on ? LOW : HIGH);
  } else {
    digitalWrite(pin, on ? HIGH : LOW);
  }
}

void terapkanRelay() {
  setRelay(PIN_RELAY_LAMPU, lampu);
  setRelay(PIN_RELAY_KIPAS, kipas);
}

float bacaLux() {
  float v = analogRead(PIN_LDR) / 4095.0f * 3.3f;
  if (v <= 0.01f || v >= 3.29f) return 0.0f;
  float r = 2000.0f * v / (1.0f - v / 3.3f);
  return powf(50e3f * powf(10.0f, 0.7f) / r, 1.0f / 0.7f);
}

void sinkronServer() {
  bool okActuator = NetHTTP::fetchActuators(lampu, kipas);
  if (!okActuator) {
    serverOk = false;
    return;
  }
  serverOk = true;
  NetHTTP::fetchRobotStatus(kondisi, teks);
}

void otomasiLokal() {
  if (suhu >= BATAS_SUHU_C) {
    kipas = true;
  } else if (suhu < BATAS_SUHU_C - 1.0f) {
    kipas = false;
  }

  if (!lampuManual) {
    lampu = pernahGerak && (millis() - gerakTerakhir < JEDA_GERAK_MS);
  }

  bool waktuTidur = false;
  if (adaRtc) {
    DateTime n = rtc.now();
    int m = n.hour() * 60 + n.minute();
    waktuTidur = (m >= JAM_TIDUR * 60 + MENIT_TIDUR) || (m < 5 * 60);
  }

  if (suhu >= BATAS_SUHU_C) {
    kondisi = "Kepanasan";
    teks = "Kamar terlalu panas";
  } else if (waktuTidur) {
    kondisi = "Mengantuk";
    teks = "Sudah waktunya tidur";
  } else {
    kondisi = "Normal";
    teks = "Siap menemani";
  }
}

void gambarMata(int x) {
  if (kondisi == "Mengantuk") {
    oled.fillRect(x - 11, 24, 22, 4, SSD1306_WHITE);
  } else if (kondisi == "Senang") {
    oled.drawLine(x - 10, 28, x, 16, SSD1306_WHITE);
    oled.drawLine(x, 16, x + 10, 28, SSD1306_WHITE);
  } else if (kondisi == "Khawatir") {
    oled.drawCircle(x, 24, 9, SSD1306_WHITE);
  } else if (kondisi == "Kepanasan") {
    int d = (x < 64) ? 9 : -9;
    oled.drawLine(x - d, 16, x + d, 24, SSD1306_WHITE);
    oled.drawLine(x + d, 24, x - d, 32, SSD1306_WHITE);
  } else {
    oled.fillRect(x - 8, 16, 16, 16, SSD1306_WHITE);
  }
}

void gambarOled() {
  if (!adaOled) return;
  oled.clearDisplay();
  oled.setTextSize(1);
  oled.setTextColor(SSD1306_WHITE);

  oled.setCursor(0, 0);
  oled.printf("%.1fC %.0f%% %.0flx", suhu, lembap, lux);

  gambarMata(38);
  gambarMata(90);

  oled.setCursor(0, 42);
  oled.print(teks.substring(0, 21));

  oled.setCursor(0, 54);
  if (adaRtc) {
    DateTime n = rtc.now();
    oled.printf("%02d:%02d ", n.hour(), n.minute());
  }
  oled.print(serverOk ? "online" : "lokal");
  oled.display();
}

void setup() {
  Serial.begin(115200);

  pinMode(PIN_RELAY_LAMPU, OUTPUT);
  pinMode(PIN_RELAY_KIPAS, OUTPUT);
  terapkanRelay();

  pinMode(PIN_PIR, INPUT);
  pinMode(PIN_BTN_LAMPU, INPUT_PULLUP);
  pinMode(PIN_BTN_TUNDA, INPUT_PULLUP);
  pinMode(PIN_BUZZER, OUTPUT);

  Wire.begin(PIN_I2C_SDA, PIN_I2C_SCL);
  adaOled = oled.begin(SSD1306_SWITCHCAPVCC, OLED_ADDR);
  adaRtc = rtc.begin();
  dht.begin();

  NetHTTP::connectWiFiNonBlocking();
  AudioI2S::init();
  AudioI2S::playTone(784, 120);
  Serial.printf("[boot] OLED:%d RTC:%d USE_SERVER:%d\n", adaOled, adaRtc, USE_SERVER);
  gambarOled();
}

void loop() {
  static bool b1 = HIGH, b2 = HIGH;
  static unsigned long t1 = 0, t2 = 0;
  static unsigned long tSensor = 0, tUi = 0, tBunyi = 0, tSinkron = 0;
  unsigned long now = millis();

  NetHTTP::connectWiFiNonBlocking();

  if (digitalRead(PIN_PIR) == HIGH) {
    gerakTerakhir = now;
    pernahGerak = true;
  }

  if (tekan(PIN_BTN_LAMPU, b1, t1)) {
    lampu = !lampu;
    lampuManual = true;
    terapkanRelay();
    NetHTTP::toggleLamp();
  }

  bool perluBunyiSekarang = (kondisi == "Mengantuk" || kondisi == "Khawatir" || kondisi == "Kepanasan");
  if (tekan(PIN_BTN_TUNDA, b2, t2)) {
    if (perluBunyiSekarang && now >= tundaSampai) {
      tundaSampai = now + TUNDA_PENGINGAT_MS;
      noTone(PIN_BUZZER);
      Serial.println("[btn] Pengingat ditunda");
    } else {
      teks = "Mendengarkan...";
      gambarOled();
      AudioI2S::playTone(1000, 100);

      size_t wavLen = 0;
      uint8_t* wav = AudioI2S::recordWav(wavLen);
      if (wav) {
        teks = "Memproses suara...";
        gambarOled();
        String balasan;
        bool ok = NetHTTP::postVoiceWav(wav, wavLen, balasan);
        free(wav);

        teks = ok ? balasan : "Gagal kirim suara";
        AudioI2S::playChime(ok);
        if (ok) sinkronServer();
      } else {
        teks = "Mic tidak siap";
        AudioI2S::playChime(false);
      }
      terapkanRelay();
      gambarOled();
    }
  }

  if (tSensor == 0 || (now - tSensor) >= SENSOR_INTERVAL_MS) {
    tSensor = now;
    float s = dht.readTemperature();
    float h = dht.readHumidity();
    if (!isnan(s) && !isnan(h)) {
      suhu = s;
      lembap = h;
      lux = bacaLux();
      bool gerak = (digitalRead(PIN_PIR) == HIGH);
      bool ok = NetHTTP::postSensor(suhu, lembap, lux, gerak);
      Serial.printf("[sensor] suhu=%.1f lembap=%.0f lux=%.0f server=%d\n",
                    suhu, lembap, lux, ok);
    }
  }

  if ((now - tUi) >= UI_INTERVAL_MS) {
    tUi = now;
    float s = dht.readTemperature();
    if (!isnan(s)) suhu = s;
    lux = bacaLux();

    if (!USE_SERVER) {
      serverOk = false;
    } else if (tSinkron == 0 || (now - tSinkron) >= ACTUATOR_INTERVAL_MS) {
      tSinkron = now;
      sinkronServer();
    }

    if (!serverOk) {
      otomasiLokal();
    }

    terapkanRelay();
    gambarOled();

    bool perluBunyi = (kondisi == "Mengantuk" || kondisi == "Khawatir" || kondisi == "Kepanasan");
    if (perluBunyi && now >= tundaSampai && (now - tBunyi) >= BUZZER_INTERVAL_MS) {
      tBunyi = now;
      tone(PIN_BUZZER, 1800, 250);
      AudioI2S::playTone(1200, 180);
    }
  }

  delay(10);
}

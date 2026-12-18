#ifndef KUBO_AUDIO_I2S_H
#define KUBO_AUDIO_I2S_H

#include <Arduino.h>
#include <driver/i2s.h>
#include <math.h>
#include "config.h"

namespace AudioI2S {

static constexpr i2s_port_t MIC_PORT = I2S_NUM_0;
static constexpr i2s_port_t AMP_PORT = I2S_NUM_1;
static bool initialized = false;

inline bool init() {
  // 1. Inisialisasi INMP441 (I2S RX - 32-bit frame, channel kiri)
  i2s_config_t micCfg = {};
  micCfg.mode = (i2s_mode_t)(I2S_MODE_MASTER | I2S_MODE_RX);
  micCfg.sample_rate = VOICE_SAMPLE_RATE;
  micCfg.bits_per_sample = I2S_BITS_PER_SAMPLE_32BIT;
  micCfg.channel_format = I2S_CHANNEL_FMT_ONLY_LEFT;
  micCfg.communication_format = I2S_COMM_FORMAT_STAND_I2S;
  micCfg.intr_alloc_flags = ESP_INTR_FLAG_LEVEL1;
  micCfg.dma_buf_count = 4;
  micCfg.dma_buf_len = 512;
  micCfg.use_apll = false;

  i2s_pin_config_t micPins = {};
  micPins.bck_io_num = PIN_I2S_MIC_SCK;
  micPins.ws_io_num = PIN_I2S_MIC_WS;
  micPins.data_out_num = I2S_PIN_NO_CHANGE;
  micPins.data_in_num = PIN_I2S_MIC_SD;

  if (i2s_driver_install(MIC_PORT, &micCfg, 0, nullptr) != ESP_OK ||
      i2s_set_pin(MIC_PORT, &micPins) != ESP_OK) {
    Serial.println("[audio] Gagal inisialisasi INMP441");
    return false;
  }

  // 2. Inisialisasi MAX98357A (I2S TX - 16-bit stereo)
  i2s_config_t ampCfg = {};
  ampCfg.mode = (i2s_mode_t)(I2S_MODE_MASTER | I2S_MODE_TX);
  ampCfg.sample_rate = VOICE_SAMPLE_RATE;
  ampCfg.bits_per_sample = I2S_BITS_PER_SAMPLE_16BIT;
  ampCfg.channel_format = I2S_CHANNEL_FMT_RIGHT_LEFT;
  ampCfg.communication_format = I2S_COMM_FORMAT_STAND_I2S;
  ampCfg.intr_alloc_flags = ESP_INTR_FLAG_LEVEL1;
  ampCfg.dma_buf_count = 4;
  ampCfg.dma_buf_len = 256;
  ampCfg.use_apll = false;
  ampCfg.tx_desc_auto_clear = true;

  i2s_pin_config_t ampPins = {};
  ampPins.bck_io_num = PIN_I2S_AMP_BCLK;
  ampPins.ws_io_num = PIN_I2S_AMP_LRC;
  ampPins.data_out_num = PIN_I2S_AMP_DIN;
  ampPins.data_in_num = I2S_PIN_NO_CHANGE;

  if (i2s_driver_install(AMP_PORT, &ampCfg, 0, nullptr) != ESP_OK ||
      i2s_set_pin(AMP_PORT, &ampPins) != ESP_OK) {
    Serial.println("[audio] Gagal inisialisasi MAX98357A");
    return false;
  }

  initialized = true;
  Serial.println("[audio] INMP441 & MAX98357A siap");
  return true;
}

inline void playTone(uint16_t freqHz, uint16_t durationMs, float volume = 0.25f) {
  if (!initialized) return;

  const size_t totalSamples = (size_t)VOICE_SAMPLE_RATE * durationMs / 1000;
  int16_t stereoChunk[256];  // 128 frame stereo
  const float twoPiF = 2.0f * 3.14159265f * (float)freqHz / (float)VOICE_SAMPLE_RATE;
  const float amp = 32767.0f * constrain(volume, 0.0f, 1.0f);

  size_t sent = 0;
  while (sent < totalSamples) {
    size_t frames = min((size_t)128, totalSamples - sent);
    for (size_t i = 0; i < frames; ++i) {
      int16_t s = (int16_t)(sinf(twoPiF * (float)(sent + i)) * amp);
      stereoChunk[2 * i] = s;
      stereoChunk[2 * i + 1] = s;
    }
    size_t bytesWritten = 0;
    i2s_write(AMP_PORT, stereoChunk, frames * 2 * sizeof(int16_t), &bytesWritten, portMAX_DELAY);
    sent += frames;
  }
  i2s_zero_dma_buffer(AMP_PORT);
}

inline void playChime(bool success) {
  if (success) {
    playTone(880, 90, 0.25f);
    playTone(1175, 140, 0.25f);
  } else {
    playTone(330, 220, 0.25f);
  }
}

inline void writeWavHeader(uint8_t* hdr, uint32_t dataBytes) {
  uint32_t fileSize = dataBytes + 36;
  uint32_t byteRate = VOICE_SAMPLE_RATE * sizeof(int16_t);
  uint16_t blockAlign = sizeof(int16_t);
  uint16_t bitsPerSample = 16;
  uint16_t channels = 1;
  uint16_t audioFormat = 1;
  uint32_t subchunk1Size = 16;
  uint32_t sampleRate = VOICE_SAMPLE_RATE;

  memcpy(hdr + 0, "RIFF", 4);
  memcpy(hdr + 4, &fileSize, 4);
  memcpy(hdr + 8, "WAVE", 4);
  memcpy(hdr + 12, "fmt ", 4);
  memcpy(hdr + 16, &subchunk1Size, 4);
  memcpy(hdr + 20, &audioFormat, 2);
  memcpy(hdr + 22, &channels, 2);
  memcpy(hdr + 24, &sampleRate, 4);
  memcpy(hdr + 28, &byteRate, 4);
  memcpy(hdr + 32, &blockAlign, 2);
  memcpy(hdr + 34, &bitsPerSample, 2);
  memcpy(hdr + 36, "data", 4);
  memcpy(hdr + 40, &dataBytes, 4);
}

// Merekam suara dari INMP441 ke buffer WAV 16-bit mono. Pemanggil wajib memanggil free().
inline uint8_t* recordWav(size_t& outSize) {
  outSize = 0;
  if (!initialized) return nullptr;

  const size_t totalSamples = (size_t)VOICE_SAMPLE_RATE * VOICE_RECORD_SEC;
  const uint32_t dataBytes = (uint32_t)(totalSamples * sizeof(int16_t));
  const size_t totalBytes = 44 + dataBytes;

  uint8_t* wav = (uint8_t*)malloc(totalBytes);
  if (!wav) {
    Serial.println("[audio] Memori tidak cukup untuk buffer WAV");
    return nullptr;
  }

  writeWavHeader(wav, dataBytes);
  int16_t* pcmOut = (int16_t*)(wav + 44);
  int32_t rawBuf[256];

  size_t recorded = 0;
  while (recorded < totalSamples) {
    size_t toRead = min((size_t)256, totalSamples - recorded);
    size_t bytesRead = 0;
    if (i2s_read(MIC_PORT, rawBuf, toRead * sizeof(int32_t), &bytesRead, portMAX_DELAY) != ESP_OK) {
      free(wav);
      return nullptr;
    }
    size_t samplesRead = bytesRead / sizeof(int32_t);
    for (size_t i = 0; i < samplesRead; ++i) {
      int32_t s = rawBuf[i] >> 14;
      if (s > 32767) s = 32767;
      if (s < -32768) s = -32768;
      pcmOut[recorded + i] = (int16_t)s;
    }
    recorded += samplesRead;
  }

  outSize = totalBytes;
  return wav;
}

}  // namespace AudioI2S

#endif

# Project Brief: Robot Asisten Meja untuk Kamar Belajar Pintar

Disusun oleh: [Nama dan NIM] · Desember 2026

## Latar Belakang dan Tujuan

Mahasiswa kerap mengerjakan tugas mendekati tenggat lalu tidur terlalu larut. Proyek ini merancang robot berbentuk kotak bernama **Kubo** yang diletakkan di meja belajar untuk mengingatkan jadwal, memantau kondisi kamar, dan mengendalikan lampu serta kipas. Pengguna mengelola semuanya melalui sebuah web.

Tujuan proyek:

- Membantu pengguna menjaga jam tidur dan tenggat tugas.
- Memantau kenyamanan ruang belajar, terutama suhu.
- Menerapkan IoT dan machine learning dalam satu sistem yang dapat didemonstrasikan.

## Ruang Lingkup

| Tahap | Fitur | Keterangan |
|---|---|---|
| 1. Inti | Monitor suhu, kelembapan, cahaya, dan gerak | Nilai terkini dan grafik di web |
| 1. Inti | Kontrol lampu dan kipas | Mode manual dan otomatis |
| 1. Inti | Manajemen jadwal tugas | Tambah, ubah, hapus, dan tandai selesai |
| 1. Inti | Pengingat tugas dan tidur | Suara, ekspresi wajah, tombol selesai atau tunda |
| 2. Tambahan | Mode belajar Pomodoro | Durasi belajar tercatat |
| 2. Tambahan | Prioritas tugas | Random Forest, dibandingkan dengan aturan manual |
| 2. Tambahan | Perintah suara | Whisper di server Flask |
| 3. Opsional | Waktu pengingat adaptif | Memakai riwayat respons pengguna |
| 3. Opsional | Bot Telegram dan keyword spotting | Dikerjakan jika waktu tersisa |

Kamera, sensor CO2, dan aplikasi ponsel tidak termasuk dalam proyek ini. Relay hanya dipakai untuk beban 5V atau 12V demi keamanan.

## Arsitektur Sistem

Server Flask di laptop menjadi penghubung. ESP32-S3 dan web berkomunikasi dengan Flask melalui HTTP REST, lalu Flask menyimpan data ke Supabase. Jika Supabase belum dikonfigurasi, data disimpan di SQLite lokal. Sistem ini tidak memakai broker MQTT.

```mermaid
flowchart LR
  R[Robot ESP32-S3] <-->|HTTP REST| L[Server Flask di laptop]
  W[Web dashboard] <-->|HTTP REST| L
  L <-->|service role key| S[(Supabase)]
  L -.->|cadangan| D[(SQLite lokal)]
```

Robot mengirim data sensor setiap satu menit dan memeriksa perintah relay serta ekspresi wajah setiap 3 detik. Server Flask harus menyala agar monitor, kontrol, dan jadwal dapat dipakai. Laptop dan robot perlu berada di jaringan WiFi yang sama.

Model prioritas tugas berupa Random Forest (`RandomForestClassifier`) dengan tiga masukan, yaitu sisa waktu ke tenggat (`sisa_jam`), tingkat kesulitan (`kesulitan`), dan durasi pengerjaan (`durasi_menit`). Model dilatih di Google Colab atau secara lokal, lalu file `priority_rf.joblib` hasilnya dimuat oleh server Flask. Jika model gagal dimuat, server memakai aturan manual.

## Perangkat dan Teknologi

| Bagian | Pilihan |
|---|---|
| Mikrokontroler | ESP32 / ESP32-S3 |
| Sensor dan waktu | DHT22, BH1750, PIR, RTC DS3231 |
| Antarmuka robot | OLED SSD1306 (128x64 I2C), mikrofon INMP441, MAX98357A dengan speaker 3W, tombol |
| Aktuator | Relay 2 channel (5V/12V) |
| Firmware | Arduino IDE untuk ESP32 / ESP32-S3 |
| Web | HTML, CSS, JavaScript, Chart.js |
| Database dan login | Supabase (PostgreSQL), SQLite lokal sebagai cadangan; Supabase Auth direncanakan |
| Server AI | Python, Flask, openai-whisper (opsional), scikit-learn, joblib |

## Rancangan Database

| Tabel | Kolom utama | Fungsi |
|---|---|---|
| data_sensor | id, suhu, kelembapan, cahaya, gerak, waktu | Riwayat kondisi kamar |
| aktuator | id, nama, status, mode, diubah_pada | Status lampu dan kipas |
| tugas | id, judul, tenggat, kesulitan, durasi_menit, prioritas, status | Daftar tugas |
| pengingat | id, tugas_id, jenis, jadwal, respons, direspons_pada | Riwayat pengingat |
| sesi_belajar | id, mulai, selesai | Catatan mode belajar |
| pengaturan | id, jam_tidur, batas_suhu, jeda_tanpa_gerak | Preferensi pengguna |

Row Level Security diaktifkan pada semua tabel. Server Flask mengakses Supabase dengan service role key yang disimpan di file .env dan tidak boleh ditulis di kode web, firmware, atau GitHub. API Flask belum memakai autentikasi, sehingga hanya dijalankan di jaringan lokal.

## Halaman Web

1. Login, saat ini masih tampilan demo.
2. Dashboard berisi kondisi kamar, grafik, dan tombol relay.
3. Tugas, untuk mengelola jadwal dan melihat prioritas.
4. Riwayat pengingat dan sesi belajar.
5. Pengaturan jam tidur, batas suhu, dan jeda sensor gerak.

## Struktur Proyek di VS Code

```
robot-asisten-meja/
  firmware/    sketch Arduino IDE (robot_meja)
  web/         halaman dashboard
  server/      Flask, layanan suara, otomasi, prioritas
  ml/          dataset, notebook Colab, file model joblib
  supabase/    skrip SQL tabel, kebijakan akses, data awal
  tests/       pengujian API
```

## Rencana Kerja

Jadwal berikut merupakan usulan selama delapan minggu dan dapat disesuaikan dengan tenggat mata kuliah.

| Minggu | Kegiatan | Hasil |
|---|---|---|
| 1 | Siapkan Supabase dan tabel | Database siap dipakai |
| 2 | Rangkai dan uji sensor | Data tampil di serial monitor |
| 3 | Hubungkan ESP32 ke server Flask | Data sensor tersimpan |
| 4 | Buat dashboard dan kontrol relay | Lampu dan kipas terkendali dari web |
| 5 | Buat jadwal dan pengingat | Tahap 1 selesai |
| 6 | Mode belajar dan prioritas tugas | Skor prioritas tampil |
| 7 | Perintah suara | Robot merespons ucapan |
| 8 | Pengujian, casing, dan laporan | Sistem siap demo |

## Status Implementasi

Status ini berdasarkan pemeriksaan kode proyek Kubo per 17 Desember 2026; backend API sudah diuji dengan `pytest`, sedangkan perangkat keras belum diuji langsung.

| Bagian | Status |
|---|---|
| Sensor, kontrol relay, manajemen tugas, mode belajar Pomodoro, grafik, ekspresi OLED | Kode tersedia (`firmware/`, `server/`, `web/`) |
| Model prioritas tugas (Random Forest + aturan manual) | Kode dan model `.joblib` tersedia (`ml/`, `server/services/priority.py`) |
| Database Supabase & cadangan SQLite lokal | Skrip SQL (`supabase/`) dan fallback SQLite (`server/db.py`) tersedia |
| Perintah suara dari robot | Endpoint server (`/api/voice/intent`, `/api/voice/command`) tersedia; mikrofon dan speaker di firmware belum diprogram |
| Suara pengingat di robot | Belum diprogram di firmware |
| Login Supabase Auth | Belum dipasang; masih menggunakan tampilan demo lokal |

## Kriteria Keberhasilan

Angka di bawah ini adalah target awal, belum hasil pengujian.

- Data sensor muncul di web paling lambat 10 detik setelah dikirim.
- Relay merespons perintah dari web dalam waktu kurang dari 5 detik.
- Pengingat berbunyi dengan selisih maksimal 1 menit dari jadwal.
- Perintah suara dikenali benar minimal 8 dari 10 percobaan di ruangan tenang.

## Risiko dan Keterbatasan

| Risiko | Penanganan |
|---|---|
| PIR tidak mendeteksi orang yang duduk diam | Beri jeda sekitar 10 menit sebelum mematikan lampu |
| Data latih model masih sedikit | Pakai aturan manual sebagai pembanding dan sebutkan dengan jelas jika datanya simulasi |
| Laptop mati atau WiFi terputus | Nyalakan server sebelum dipakai; penyimpanan jadwal di ESP32 menjadi pengembangan lanjutan |
| Project Supabase gratis dijeda saat lama tidak aktif | Periksa dan aktifkan kembali sebelum demo |

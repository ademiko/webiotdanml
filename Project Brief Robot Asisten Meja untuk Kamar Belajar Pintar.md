# Project Brief: Robot Asisten Meja untuk Kamar Belajar Pintar

Disusun oleh: \[Nama dan NIM\] · Desember 2026

## Latar Belakang dan Tujuan

Mahasiswa kerap mengerjakan tugas mendekati tenggat lalu tidur terlalu larut. Proyek ini merancang robot berbentuk kotak yang diletakkan di meja belajar untuk mengingatkan jadwal, memantau kondisi kamar, dan mengendalikan lampu serta kipas. Pengguna mengelola semuanya melalui sebuah web.

Tujuan proyek:

- Membantu pengguna menjaga jam tidur dan tenggat tugas.
- Memantau kenyamanan ruang belajar, terutama suhu.
- Menerapkan IoT dan machine learning dalam satu sistem yang dapat didemonstrasikan.

## Ruang Lingkup

| Tahap | Fitur | Keterangan |
| --- | --- | --- |
| 1. Inti | Monitor suhu, kelembapan, cahaya, dan gerak | Nilai terkini dan grafik di web |
| 1. Inti | Kontrol lampu dan kipas | Mode manual dan otomatis |
| 1. Inti | Manajemen jadwal tugas | Tambah, ubah, hapus, dan tandai selesai |
| 1. Inti | Pengingat tugas dan tidur | Suara, ekspresi wajah, tombol selesai atau tunda |
| 2. Tambahan | Mode belajar Pomodoro | Durasi belajar tercatat |
| 2. Tambahan | Prioritas tugas | Aturan manual, kemudian Random Forest |
| 2. Tambahan | Perintah suara | Tombol bicara dan Whisper di laptop |
| 3. Opsional | Waktu pengingat adaptif | Memakai riwayat respons pengguna |
| 3. Opsional | Bot Telegram dan keyword spotting | Dikerjakan jika waktu tersisa |

Kamera, sensor CO2, dan aplikasi ponsel tidak termasuk dalam proyek ini. Relay hanya dipakai untuk beban 5V atau 12V demi keamanan.

## Arsitektur Sistem

Supabase menjadi pusat data. ESP32-S3 dan web sama-sama membaca serta menulis ke sana, sehingga versi awal tidak memerlukan broker MQTT.

```mermaid
flowchart LR
  R[Robot ESP32-S3] <-->|HTTPS REST| S[(Supabase)]
  W[Web dashboard] <-->|supabase-js dan Realtime| S
  R <-->|audio dan balasan| L[Server Flask di laptop]
  L <-->|data tugas dan prioritas| S
```

Robot mengirim data sensor setiap satu menit dan memeriksa perintah relay setiap beberapa detik. Server Flask hanya diperlukan untuk fitur suara dan machine learning. Jika laptop mati, monitor dan kontrol tetap berjalan selama ada internet. Jadwal terdekat juga disimpan di ESP32 agar pengingat tetap berbunyi saat koneksi terputus.

## Perangkat dan Teknologi

| Bagian | Pilihan |
| --- | --- |
| Mikrokontroler | ESP32-S3 |
| Sensor dan waktu | DHT22 atau SHT31, BH1750, PIR, RTC DS3231 |
| Antarmuka robot | OLED, mikrofon INMP441, MAX98357A dengan speaker 3W, tombol |
| Aktuator | Relay 2 channel |
| Firmware | VS Code dengan PlatformIO, framework Arduino |
| Web | HTML, CSS, JavaScript, Chart.js |
| Database dan login | Supabase (PostgreSQL, Auth, Realtime) |
| Server AI | Python, Flask, Whisper, scikit-learn |

## Rancangan Database

| Tabel | Kolom utama | Fungsi |
| --- | --- | --- |
| data\_sensor | id, suhu, kelembapan, cahaya, gerak, waktu | Riwayat kondisi kamar |
| aktuator | id, nama, status, mode, diubah\_pada | Status lampu dan kipas |
| tugas | id, judul, tenggat, kesulitan, durasi\_menit, prioritas, status | Daftar tugas |
| pengingat | id, tugas\_id, jenis, jadwal, respons, direspons\_pada | Riwayat pengingat |
| sesi\_belajar | id, mulai, selesai | Catatan mode belajar |
| pengaturan | id, jam\_tidur, batas\_suhu, jeda\_tanpa\_gerak | Preferensi pengguna |

Row Level Security diaktifkan pada semua tabel. Web memakai login Supabase Auth, sedangkan robot memakai akun khusus perangkat. Secret key hanya disimpan di server Flask dan tidak boleh ditulis di kode web maupun firmware.

## Halaman Web

1. Login.
2. Dashboard berisi kondisi kamar, grafik, dan tombol relay.
3. Tugas, untuk mengelola jadwal dan melihat prioritas.
4. Riwayat pengingat dan sesi belajar.
5. Pengaturan jam tidur, batas suhu, dan jeda sensor gerak.

## Struktur Proyek di VS Code

```
robot-asisten-meja/
  firmware/    kode ESP32 (PlatformIO)
  web/         halaman dashboard
  server/      Flask, Whisper, dan model ML
  ml/          dataset dan notebook
  supabase/    skrip SQL tabel dan kebijakan akses
```

## Rencana Kerja

Jadwal berikut merupakan usulan selama delapan minggu dan dapat disesuaikan dengan tenggat mata kuliah.

| Minggu | Kegiatan | Hasil |
| --- | --- | --- |
| 1 | Siapkan Supabase dan tabel | Database siap dipakai |
| 2 | Rangkai dan uji sensor | Data tampil di serial monitor |
| 3 | Hubungkan ESP32 ke Supabase | Data sensor tersimpan |
| 4 | Buat dashboard dan kontrol relay | Lampu dan kipas terkendali dari web |
| 5 | Buat jadwal dan pengingat | Tahap 1 selesai |
| 6 | Mode belajar dan prioritas tugas | Skor prioritas tampil |
| 7 | Perintah suara | Robot merespons ucapan |
| 8 | Pengujian, casing, dan laporan | Sistem siap demo |

## Kriteria Keberhasilan

Angka di bawah ini adalah target awal, belum hasil pengujian.

- Data sensor muncul di web paling lambat 10 detik setelah dikirim.
- Relay merespons perintah dari web dalam waktu kurang dari 5 detik.
- Pengingat berbunyi dengan selisih maksimal 1 menit dari jadwal.
- Perintah suara dikenali benar minimal 8 dari 10 percobaan di ruangan tenang.

## Risiko dan Keterbatasan

| Risiko | Penanganan |
| --- | --- |
| PIR tidak mendeteksi orang yang duduk diam | Beri jeda sekitar 10 menit sebelum mematikan lampu |
| Data latih model masih sedikit | Pakai aturan manual sebagai pembanding dan jelaskan keterbatasannya |
| Internet terputus | Simpan jadwal terdekat di ESP32 |
| Project Supabase gratis dijeda saat lama tidak aktif | Periksa dan aktifkan kembali sebelum demo |

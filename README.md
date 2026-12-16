# Backend Robot Asisten Meja (Kubo)

Backend untuk sistem kamar belajar pintar **Kubo** sesuai spesifikasi pada [Project Brief Robot Asisten Meja untuk Kamar Belajar Pintar.md](file:///D:/Semester5/kelompok2/Project%20Brief%20Robot%20Asisten%20Meja%20untuk%20Kamar%20Belajar%20Pintar.md) dan [DESIGN.md](file:///D:/Semester5/kelompok2/DESIGN.md).

## Struktur Folder

- `supabase/` — Skrip SQL tabel (`01_schema.sql`), kebijakan Row Level Security (`02_rls_policies.sql`), dan data awal (`03_seed.sql`).
- `server/` — Server Flask (REST API, otomasi lampu/kipas, ekspresi wajah OLED, integrasi Supabase & fallback SQLite, serta endpoint perintah suara Whisper).
- `ml/` — Dataset sintetis dan skrip pelatihan model Random Forest (`train_priority_model.py`) untuk prioritas tugas.
- `tests/` — Unit test API backend.

## Cara Menjalankan

1. Pasang dependensi:
   ```powershell
   pip install -r requirements.txt
   ```
2. (Opsional) Latih model Random Forest prioritas tugas:
   ```powershell
   python -m ml.train_priority_model
   ```
3. (Opsional) Salin `.env.example` ke `.env` dan isi `SUPABASE_URL` serta `SUPABASE_SERVICE_ROLE_KEY`. Jika dikosongkan, server otomatis memakai SQLite lokal.
4. Jalankan server Flask:
   ```powershell
   python -m server.app
   ```

## Daftar Endpoint Utama

- `GET /api/health` — Status server, database aktif, dan status model ML.
- `GET /api/robot/status` — Status koneksi robot & ekspresi wajah OLED (`Normal`, `Senang`, `Mengantuk`, `Khawatir`, `Kepanasan`).
- `GET / POST /api/sensor` — Riwayat & kirim data sensor (`suhu`, `kelembapan`, `cahaya`, `gerak`).
- `GET /api/aktuator`, `PATCH /api/aktuator/<nama>`, `POST /api/aktuator/<nama>/toggle` — Kontrol `lampu` dan `kipas` (`manual` / `otomatis`).
- `GET / POST /api/tugas`, `PATCH / DELETE /api/tugas/<id>`, `POST /api/tugas/prioritas/recalculate` — Manajemen tugas & prediksi prioritas.
- `GET / POST /api/pengingat`, `POST /api/pengingat/<id>/respond` — Riwayat & respons pengingat.
- `GET /api/sesi-belajar`, `POST /api/sesi-belajar/start`, `POST /api/sesi-belajar/stop` — Mode belajar Pomodoro & ringkasan harian.
- `GET / PATCH /api/pengaturan` — Jam tidur, batas suhu, jeda tanpa gerak.
- `POST /api/voice/intent` & `POST /api/voice/command` — Perintah suara bahasa Indonesia.

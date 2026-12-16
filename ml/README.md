# Machine Learning Prioritas Tugas (Google Colab & Lokal)

Folder `ml/` berisi notebook Google Colab, dataset, dan file model `.joblib` hasil pelatihan.

## Alur Menggunakan Google Colab

1. Buka [train_priority_colab.ipynb](file:///D:/Semester5/kelompok2/ml/train_priority_colab.ipynb) di **Google Colab**.
2. Opsional: unggah dataset Anda sendiri (`dataset_tugas.csv`) dengan kolom `sisa_jam`, `kesulitan`, `durasi_menit`, `prioritas` (`Tinggi`, `Sedang`, `Rendah`).
3. Jalankan semua sel hingga sel terakhir mengunduh `priority_rf.joblib`.
4. Letakkan file `priority_rf.joblib` hasil unduhan ke folder ini: `ml/priority_rf.joblib`.
5. Jalankan ulang server Flask (`python -m server.app`) atau panggil `GET /api/health` untuk memastikan `"ml_model_loaded": true`.

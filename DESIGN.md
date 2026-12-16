# DESIGN.md: Web Robot Asisten Meja

Nama sementara: **Kubo**. Web untuk memantau kamar belajar, mengatur tugas, dan mengendalikan lampu serta kipas.

## 1. Arah desain

Dunia balok (voxel) yang cerah, tenang, dan hangat. Referensi hanya diambil suasananya: langit biru muda, panel krem, hijau rumput, dan judul bergaya piksel.

- Ilustrasi besar ada di satu tempat, yaitu hero Dashboard. Halaman lain dibuat tenang.
- Angka dan tombol harus lebih menonjol daripada hiasan.
- Semua karakter dan aset dibuat sendiri. Jangan memakai karakter, logo, tekstur, atau font dari Minecraft.

## 2. Warna

| Token | Hex | Pemakaian |
|---|---|---|
| `--rumput` | `#6BAF5D` | Aksen, grafik, indikator aktif |
| `--rumput-tua` | `#44722F` | Tombol utama, tautan |
| `--kayu` | `#B57A4E` | Ikon, garis hias, grafik suhu |
| `--pasir` | `#F5E6D3` | Latar kartu sorot |
| `--langit` | `#A7D8FF` | Hero, grafik kelembapan |
| `--kertas` | `#F9FAFB` | Latar halaman |
| `--tinta` | `#2F2A26` | Teks utama |
| `--bahaya` | `#B3402E` | Hapus, galat, suhu terlalu panas |

Teks putih hanya dipakai di atas `--rumput-tua` atau `--bahaya`. Hijau muda terlalu pucat untuk teks kecil.

## 3. Tipografi

| Peran | Font | Ukuran desktop / ponsel | Tebal |
|---|---|---|---|
| Judul hero | Pixelify Sans | 56 / 36 px | 700 |
| Judul halaman | Pixelify Sans | 32 / 26 px | 600 |
| Judul kartu | Inter | 16 px | 600 |
| Isi | Inter | 16 px | 400 |
| Keterangan | Inter | 13 px | 400 |
| Angka sensor | Inter, `tabular-nums` | 36 / 30 px | 700 |

Kedua font tersedia di Google Fonts. Font piksel tidak dipakai untuk paragraf atau tabel.

## 4. Jarak dan bentuk

- Kelipatan jarak: 4, 8, 16, 24, 32, 48 px.
- Radius: kartu 16 px, tombol 10 px, gambar 20 px.
- Bayangan kartu: `0 6px 20px rgba(47,42,38,0.08)`.
- Lebar konten maksimal 1120 px.
- Ciri khas: tombol utama punya "sisi balok", yaitu `box-shadow: 0 4px 0 #2F5220`. Saat ditekan, tombol turun 3 px.

## 5. Token CSS

```css
:root {
  --rumput: #6BAF5D;
  --rumput-tua: #44722F;
  --kayu: #B57A4E;
  --pasir: #F5E6D3;
  --langit: #A7D8FF;
  --kertas: #F9FAFB;
  --kartu: #FFFFFF;
  --tinta: #2F2A26;
  --bahaya: #B3402E;

  --font-judul: "Pixelify Sans", monospace;
  --font-isi: "Inter", system-ui, sans-serif;

  --r-tombol: 10px;
  --r-kartu: 16px;
  --bayang: 0 6px 20px rgba(47, 42, 38, 0.08);
}
```

## 6. Komponen

| Komponen | Aturan |
|---|---|
| Navbar | Logo kubus, menu Dashboard, Tugas, Riwayat, Pengaturan. Menu aktif bergaris bawah hijau |
| Tombol utama | Latar `--rumput-tua`, teks putih, tinggi minimal 44 px |
| Tombol sekunder | Latar putih, garis `--rumput-tua` |
| Kartu sensor | Ikon, nama, angka besar, satuan, waktu pembaruan |
| Saklar relay | Selalu ada teks "Menyala" atau "Mati", tidak hanya warna |
| Item tugas | Kotak centang, judul, tenggat, label prioritas |
| Label prioritas | Tinggi (merah), Sedang (kayu), Rendah (hijau), disertai teks |
| Grafik | Chart.js, garis 2 px, maksimal dua seri per grafik |

## 7. Tata letak halaman

### Dashboard

```
+----------------------------------------------+
| Logo      Dashboard Tugas Riwayat Pengaturan |
+----------------------------------------------+
| HERO: "Halo, waktunya belajar"   [ilustrasi] |
| Tugas terdekat      [Mulai belajar]          |
+-----------+-----------+-----------+----------+
| Suhu      | Lembap    | Cahaya    | Gerak    |
+-----------+-----------+-----------+----------+
| Grafik suhu & lembap      | Lampu  [saklar]  |
|                           | Kipas  [saklar]  |
+---------------------------+------------------+
```

### Halaman lain

| Halaman | Isi |
|---|---|
| Login | Kartu di tengah, latar langit dan bukit balok |
| Tugas | Tombol "Tambah tugas", daftar urut prioritas, filter status |
| Riwayat | Tabel pengingat dan total durasi belajar per hari |
| Pengaturan | Jam tidur, batas suhu, jeda sensor gerak, tombol "Simpan perubahan" |

## 8. Maskot dan wajah OLED

Maskotnya robot kubus krem dengan antena kecil berujung daun. Wajah di web sama dengan wajah di OLED.

| Kondisi | Mata | Teks |
|---|---|---|
| Normal | `■ ■` | Siap menemani |
| Senang | `^ ^` | Tugas selesai! |
| Mengantuk | `- -` | Sudah waktunya tidur |
| Khawatir | `o o` | Tenggat sudah dekat |
| Kepanasan | `> <` | Kamar terlalu panas |

## 9. Ilustrasi

Aset yang dibutuhkan: hero (meja belajar balok dengan maskot di dekat jendela), latar login (bukit dan awan), serta gambar keadaan kosong.

Contoh prompt:

> Original voxel-style study desk by a window, small cream cube robot with a leaf antenna, soft morning sky, warm pastel colors, empty space on the left for text, no game characters, no logos.

Format WebP, maksimal 300 KB per gambar.

## 10. Kondisi antarmuka

| Kondisi | Pesan |
|---|---|
| Memuat | Kotak abu-abu seukuran konten |
| Belum ada tugas | "Belum ada tugas. Tambahkan tugas pertamamu." |
| Robot terputus | "Robot belum mengirim data sejak 14.05. Periksa daya dan WiFi." |
| Gagal menyimpan | "Perubahan belum tersimpan. Periksa koneksi lalu coba lagi." |

## 11. Responsif dan aksesibilitas

- Di bawah 768 px: kartu sensor menjadi 2 kolom, grafik dan saklar ditumpuk, menu pindah ke bawah layar.
- Fokus keyboard terlihat: `outline: 3px solid #1F5F99`.
- Gambar diberi teks alternatif.
- Animasi dimatikan jika pengguna memilih `prefers-reduced-motion`.

-- Kebijakan Row Level Security (RLS) untuk seluruh tabel
-- Web menggunakan akun user Supabase Auth (authenticated)
-- Robot ESP32-S3 menggunakan akun khusus perangkat (authenticated)
-- Server Flask menggunakan service_role key (bypass RLS secara aman di server)

ALTER TABLE public.data_sensor ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.aktuator ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.tugas ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.pengingat ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.sesi_belajar ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.pengaturan ENABLE ROW LEVEL SECURITY;

-- Kebijakan akses untuk pengguna terautentikasi (Web & Akun Perangkat Robot)
-- Catatan: Untuk produksi multi-pengguna, tambahkan kolom user_id = auth.uid().
-- Untuk proyek kelompok/single-user room, seluruh authenticated user diizinkan
-- membaca dan memperbarui data kamar, sedangkan anon ditolak.

CREATE POLICY "Authenticated dapat membaca data_sensor"
    ON public.data_sensor FOR SELECT
    TO authenticated
    USING (true);

CREATE POLICY "Authenticated dapat menambah data_sensor"
    ON public.data_sensor FOR INSERT
    TO authenticated
    WITH CHECK (true);

CREATE POLICY "Authenticated dapat membaca aktuator"
    ON public.aktuator FOR SELECT
    TO authenticated
    USING (true);

CREATE POLICY "Authenticated dapat mengubah aktuator"
    ON public.aktuator FOR UPDATE
    TO authenticated
    USING (true)
    WITH CHECK (true);

CREATE POLICY "Authenticated dapat mengelola tugas"
    ON public.tugas FOR ALL
    TO authenticated
    USING (true)
    WITH CHECK (true);

CREATE POLICY "Authenticated dapat mengelola pengingat"
    ON public.pengingat FOR ALL
    TO authenticated
    USING (true)
    WITH CHECK (true);

CREATE POLICY "Authenticated dapat mengelola sesi_belajar"
    ON public.sesi_belajar FOR ALL
    TO authenticated
    USING (true)
    WITH CHECK (true);

CREATE POLICY "Authenticated dapat membaca dan mengubah pengaturan"
    ON public.pengaturan FOR SELECT
    TO authenticated
    USING (true);

CREATE POLICY "Authenticated dapat memperbarui pengaturan"
    ON public.pengaturan FOR UPDATE
    TO authenticated
    USING (true)
    WITH CHECK (true);

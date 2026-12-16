-- Data awal (seed) untuk aktuator dan pengaturan

INSERT INTO public.aktuator (nama, status, mode)
VALUES
    ('lampu', FALSE, 'manual'),
    ('kipas', FALSE, 'manual')
ON CONFLICT (nama) DO NOTHING;

INSERT INTO public.pengaturan (id, jam_tidur, batas_suhu, jeda_tanpa_gerak)
VALUES (1, '22:30:00', 30.0, 10)
ON CONFLICT (id) DO NOTHING;

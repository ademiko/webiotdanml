"""Lapisan akses database (Supabase dengan fallback SQLite lokal)."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from server.config import Config


def utc_now_iso() -> str:
    """Mengembalikan waktu UTC saat ini dalam format ISO-8601."""
    return datetime.now(timezone.utc).isoformat()


class BaseRepository:
    """Antarmuka dasar operasi database Kubo."""

    backend_name: str = "base"

    def insert_sensor(
        self,
        suhu: float,
        kelembapan: float,
        cahaya: float,
        gerak: bool,
        waktu: Optional[str] = None,
    ) -> dict[str, Any]:
        raise NotImplementedError

    def get_latest_sensor(self) -> Optional[dict[str, Any]]:
        raise NotImplementedError

    def get_sensor_history(self, limit: int = 50) -> list[dict[str, Any]]:
        raise NotImplementedError

    def list_aktuator(self) -> list[dict[str, Any]]:
        raise NotImplementedError

    def get_aktuator(self, nama: str) -> Optional[dict[str, Any]]:
        raise NotImplementedError

    def update_aktuator(
        self,
        nama: str,
        status: Optional[bool] = None,
        mode: Optional[str] = None,
    ) -> Optional[dict[str, Any]]:
        raise NotImplementedError

    def list_tugas(self, status: Optional[str] = None) -> list[dict[str, Any]]:
        raise NotImplementedError

    def get_tugas(self, tugas_id: int) -> Optional[dict[str, Any]]:
        raise NotImplementedError

    def create_tugas(
        self,
        judul: str,
        tenggat: str,
        kesulitan: int,
        durasi_menit: int,
        prioritas: str,
        status: str = "belum",
    ) -> dict[str, Any]:
        raise NotImplementedError

    def update_tugas(self, tugas_id: int, fields: dict[str, Any]) -> Optional[dict[str, Any]]:
        raise NotImplementedError

    def delete_tugas(self, tugas_id: int) -> bool:
        raise NotImplementedError

    def list_pengingat(self, limit: int = 50) -> list[dict[str, Any]]:
        raise NotImplementedError

    def create_pengingat(
        self, tugas_id: Optional[int], jenis: str, jadwal: str
    ) -> dict[str, Any]:
        raise NotImplementedError

    def respond_pengingat(
        self, pengingat_id: int, respons: str
    ) -> Optional[dict[str, Any]]:
        raise NotImplementedError

    def list_sesi_belajar(self, limit: int = 50) -> list[dict[str, Any]]:
        raise NotImplementedError

    def get_active_sesi_belajar(self) -> Optional[dict[str, Any]]:
        raise NotImplementedError

    def start_sesi_belajar(self) -> dict[str, Any]:
        raise NotImplementedError

    def stop_sesi_belajar(self, sesi_id: Optional[int] = None) -> Optional[dict[str, Any]]:
        raise NotImplementedError

    def get_pengaturan(self) -> dict[str, Any]:
        raise NotImplementedError

    def update_pengaturan(self, fields: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError


class SQLiteRepository(BaseRepository):
    """Implementasi SQLite lokal untuk pengembangan, demo offline, dan unit test."""

    backend_name = "sqlite"

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        if db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        cur = self._conn.cursor()
        cur.executescript(
            """
            CREATE TABLE IF NOT EXISTS data_sensor (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                suhu REAL NOT NULL,
                kelembapan REAL NOT NULL,
                cahaya REAL NOT NULL,
                gerak INTEGER NOT NULL DEFAULT 0,
                waktu TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS aktuator (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nama TEXT NOT NULL UNIQUE,
                status INTEGER NOT NULL DEFAULT 0,
                mode TEXT NOT NULL DEFAULT 'manual',
                diubah_pada TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS tugas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                judul TEXT NOT NULL,
                tenggat TEXT NOT NULL,
                kesulitan INTEGER NOT NULL DEFAULT 2,
                durasi_menit INTEGER NOT NULL DEFAULT 60,
                prioritas TEXT NOT NULL DEFAULT 'Sedang',
                status TEXT NOT NULL DEFAULT 'belum',
                dibuat_pada TEXT NOT NULL,
                diubah_pada TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS pengingat (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tugas_id INTEGER REFERENCES tugas(id) ON DELETE SET NULL,
                jenis TEXT NOT NULL,
                jadwal TEXT NOT NULL,
                respons TEXT,
                direspons_pada TEXT
            );

            CREATE TABLE IF NOT EXISTS sesi_belajar (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                mulai TEXT NOT NULL,
                selesai TEXT
            );

            CREATE TABLE IF NOT EXISTS pengaturan (
                id INTEGER PRIMARY KEY,
                jam_tidur TEXT NOT NULL DEFAULT '22:30:00',
                batas_suhu REAL NOT NULL DEFAULT 30.0,
                jeda_tanpa_gerak INTEGER NOT NULL DEFAULT 10,
                diubah_pada TEXT NOT NULL
            );
            """
        )
        now = utc_now_iso()
        cur.execute(
            "INSERT OR IGNORE INTO aktuator (nama, status, mode, diubah_pada) VALUES (?, ?, ?, ?)",
            ("lampu", 0, "manual", now),
        )
        cur.execute(
            "INSERT OR IGNORE INTO aktuator (nama, status, mode, diubah_pada) VALUES (?, ?, ?, ?)",
            ("kipas", 0, "manual", now),
        )
        cur.execute(
            "INSERT OR IGNORE INTO pengaturan (id, jam_tidur, batas_suhu, jeda_tanpa_gerak, diubah_pada) VALUES (1, '22:30:00', 30.0, 10, ?)",
            (now,),
        )
        self._conn.commit()

    @staticmethod
    def _row_to_dict(row: Optional[sqlite3.Row], bool_cols: tuple[str, ...] = ()) -> Optional[dict[str, Any]]:
        if row is None:
            return None
        d = dict(row)
        for col in bool_cols:
            if col in d and d[col] is not None:
                d[col] = bool(d[col])
        return d

    def insert_sensor(
        self,
        suhu: float,
        kelembapan: float,
        cahaya: float,
        gerak: bool,
        waktu: Optional[str] = None,
    ) -> dict[str, Any]:
        ts = waktu or utc_now_iso()
        cur = self._conn.cursor()
        cur.execute(
            "INSERT INTO data_sensor (suhu, kelembapan, cahaya, gerak, waktu) VALUES (?, ?, ?, ?, ?)",
            (float(suhu), float(kelembapan), float(cahaya), int(bool(gerak)), ts),
        )
        self._conn.commit()
        row = self._conn.execute(
            "SELECT * FROM data_sensor WHERE id = ?", (cur.lastrowid,)
        ).fetchone()
        return self._row_to_dict(row, ("gerak",)) or {}

    def get_latest_sensor(self) -> Optional[dict[str, Any]]:
        row = self._conn.execute(
            "SELECT * FROM data_sensor ORDER BY id DESC LIMIT 1"
        ).fetchone()
        return self._row_to_dict(row, ("gerak",))

    def get_sensor_history(self, limit: int = 50) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT * FROM data_sensor ORDER BY id DESC LIMIT ?", (int(limit),)
        ).fetchall()
        return [self._row_to_dict(r, ("gerak",)) for r in rows if r is not None]

    def list_aktuator(self) -> list[dict[str, Any]]:
        rows = self._conn.execute("SELECT * FROM aktuator ORDER BY id ASC").fetchall()
        return [self._row_to_dict(r, ("status",)) for r in rows if r is not None]

    def get_aktuator(self, nama: str) -> Optional[dict[str, Any]]:
        row = self._conn.execute(
            "SELECT * FROM aktuator WHERE nama = ?", (nama,)
        ).fetchone()
        return self._row_to_dict(row, ("status",))

    def update_aktuator(
        self,
        nama: str,
        status: Optional[bool] = None,
        mode: Optional[str] = None,
    ) -> Optional[dict[str, Any]]:
        existing = self.get_aktuator(nama)
        if not existing:
            return None
        new_status = int(bool(status)) if status is not None else int(existing["status"])
        new_mode = mode if mode is not None else existing["mode"]
        now = utc_now_iso()
        self._conn.execute(
            "UPDATE aktuator SET status = ?, mode = ?, diubah_pada = ? WHERE nama = ?",
            (new_status, new_mode, now, nama),
        )
        self._conn.commit()
        return self.get_aktuator(nama)

    def list_tugas(self, status: Optional[str] = None) -> list[dict[str, Any]]:
        if status:
            rows = self._conn.execute(
                "SELECT * FROM tugas WHERE status = ? ORDER BY tenggat ASC", (status,)
            ).fetchall()
        else:
            rows = self._conn.execute(
                "SELECT * FROM tugas ORDER BY tenggat ASC"
            ).fetchall()
        return [dict(r) for r in rows]

    def get_tugas(self, tugas_id: int) -> Optional[dict[str, Any]]:
        row = self._conn.execute(
            "SELECT * FROM tugas WHERE id = ?", (int(tugas_id),)
        ).fetchone()
        return dict(row) if row else None

    def create_tugas(
        self,
        judul: str,
        tenggat: str,
        kesulitan: int,
        durasi_menit: int,
        prioritas: str,
        status: str = "belum",
    ) -> dict[str, Any]:
        now = utc_now_iso()
        cur = self._conn.cursor()
        cur.execute(
            """
            INSERT INTO tugas (judul, tenggat, kesulitan, durasi_menit, prioritas, status, dibuat_pada, diubah_pada)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (judul, tenggat, int(kesulitan), int(durasi_menit), prioritas, status, now, now),
        )
        self._conn.commit()
        return self.get_tugas(cur.lastrowid) or {}

    def update_tugas(self, tugas_id: int, fields: dict[str, Any]) -> Optional[dict[str, Any]]:
        existing = self.get_tugas(tugas_id)
        if not existing:
            return None
        allowed = {"judul", "tenggat", "kesulitan", "durasi_menit", "prioritas", "status"}
        updates = {k: v for k, v in fields.items() if k in allowed and v is not None}
        if not updates:
            return existing
        updates["diubah_pada"] = utc_now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        values = list(updates.values()) + [int(tugas_id)]
        self._conn.execute(f"UPDATE tugas SET {set_clause} WHERE id = ?", values)
        self._conn.commit()
        return self.get_tugas(tugas_id)

    def delete_tugas(self, tugas_id: int) -> bool:
        cur = self._conn.execute("DELETE FROM tugas WHERE id = ?", (int(tugas_id),))
        self._conn.commit()
        return cur.rowcount > 0

    def list_pengingat(self, limit: int = 50) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT * FROM pengingat ORDER BY jadwal DESC LIMIT ?", (int(limit),)
        ).fetchall()
        return [dict(r) for r in rows]

    def create_pengingat(
        self, tugas_id: Optional[int], jenis: str, jadwal: str
    ) -> dict[str, Any]:
        cur = self._conn.cursor()
        cur.execute(
            "INSERT INTO pengingat (tugas_id, jenis, jadwal) VALUES (?, ?, ?)",
            (tugas_id, jenis, jadwal),
        )
        self._conn.commit()
        row = self._conn.execute(
            "SELECT * FROM pengingat WHERE id = ?", (cur.lastrowid,)
        ).fetchone()
        return dict(row) if row else {}

    def respond_pengingat(
        self, pengingat_id: int, respons: str
    ) -> Optional[dict[str, Any]]:
        now = utc_now_iso()
        cur = self._conn.execute(
            "UPDATE pengingat SET respons = ?, direspons_pada = ? WHERE id = ?",
            (respons, now, int(pengingat_id)),
        )
        self._conn.commit()
        if cur.rowcount == 0:
            return None
        row = self._conn.execute(
            "SELECT * FROM pengingat WHERE id = ?", (int(pengingat_id),)
        ).fetchone()
        return dict(row) if row else None

    def list_sesi_belajar(self, limit: int = 50) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT * FROM sesi_belajar ORDER BY id DESC LIMIT ?", (int(limit),)
        ).fetchall()
        return [dict(r) for r in rows]

    def get_active_sesi_belajar(self) -> Optional[dict[str, Any]]:
        row = self._conn.execute(
            "SELECT * FROM sesi_belajar WHERE selesai IS NULL ORDER BY id DESC LIMIT 1"
        ).fetchone()
        return dict(row) if row else None

    def start_sesi_belajar(self) -> dict[str, Any]:
        active = self.get_active_sesi_belajar()
        if active:
            return active
        now = utc_now_iso()
        cur = self._conn.cursor()
        cur.execute("INSERT INTO sesi_belajar (mulai) VALUES (?)", (now,))
        self._conn.commit()
        row = self._conn.execute(
            "SELECT * FROM sesi_belajar WHERE id = ?", (cur.lastrowid,)
        ).fetchone()
        return dict(row) if row else {}

    def stop_sesi_belajar(self, sesi_id: Optional[int] = None) -> Optional[dict[str, Any]]:
        target = (
            self._conn.execute("SELECT * FROM sesi_belajar WHERE id = ?", (int(sesi_id),)).fetchone()
            if sesi_id is not None
            else self._conn.execute(
                "SELECT * FROM sesi_belajar WHERE selesai IS NULL ORDER BY id DESC LIMIT 1"
            ).fetchone()
        )
        if not target:
            return None
        now = utc_now_iso()
        self._conn.execute(
            "UPDATE sesi_belajar SET selesai = ? WHERE id = ?",
            (now, target["id"]),
        )
        self._conn.commit()
        row = self._conn.execute(
            "SELECT * FROM sesi_belajar WHERE id = ?", (target["id"],)
        ).fetchone()
        return dict(row) if row else None

    def get_pengaturan(self) -> dict[str, Any]:
        row = self._conn.execute("SELECT * FROM pengaturan WHERE id = 1").fetchone()
        return dict(row) if row else {
            "id": 1,
            "jam_tidur": "22:30:00",
            "batas_suhu": 30.0,
            "jeda_tanpa_gerak": 10,
        }

    def update_pengaturan(self, fields: dict[str, Any]) -> dict[str, Any]:
        allowed = {"jam_tidur", "batas_suhu", "jeda_tanpa_gerak"}
        updates = {k: v for k, v in fields.items() if k in allowed and v is not None}
        if not updates:
            return self.get_pengaturan()
        updates["diubah_pada"] = utc_now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        values = list(updates.values())
        self._conn.execute(f"UPDATE pengaturan SET {set_clause} WHERE id = 1", values)
        self._conn.commit()
        return self.get_pengaturan()


class SupabaseRepository(BaseRepository):
    """Implementasi Supabase menggunakan service_role key di server Flask."""

    backend_name = "supabase"

    def __init__(self, url: str, service_key: str) -> None:
        from supabase import create_client

        self.client = create_client(url, service_key)

    def insert_sensor(
        self,
        suhu: float,
        kelembapan: float,
        cahaya: float,
        gerak: bool,
        waktu: Optional[str] = None,
    ) -> dict[str, Any]:
        payload = {
            "suhu": float(suhu),
            "kelembapan": float(kelembapan),
            "cahaya": float(cahaya),
            "gerak": bool(gerak),
            "waktu": waktu or utc_now_iso(),
        }
        res = self.client.table("data_sensor").insert(payload).execute()
        return res.data[0] if res.data else payload

    def get_latest_sensor(self) -> Optional[dict[str, Any]]:
        res = (
            self.client.table("data_sensor")
            .select("*")
            .order("waktu", desc=True)
            .limit(1)
            .execute()
        )
        return res.data[0] if res.data else None

    def get_sensor_history(self, limit: int = 50) -> list[dict[str, Any]]:
        res = (
            self.client.table("data_sensor")
            .select("*")
            .order("waktu", desc=True)
            .limit(int(limit))
            .execute()
        )
        return res.data or []

    def list_aktuator(self) -> list[dict[str, Any]]:
        res = self.client.table("aktuator").select("*").order("id").execute()
        return res.data or []

    def get_aktuator(self, nama: str) -> Optional[dict[str, Any]]:
        res = self.client.table("aktuator").select("*").eq("nama", nama).limit(1).execute()
        return res.data[0] if res.data else None

    def update_aktuator(
        self,
        nama: str,
        status: Optional[bool] = None,
        mode: Optional[str] = None,
    ) -> Optional[dict[str, Any]]:
        updates: dict[str, Any] = {"diubah_pada": utc_now_iso()}
        if status is not None:
            updates["status"] = bool(status)
        if mode is not None:
            updates["mode"] = mode
        res = (
            self.client.table("aktuator")
            .update(updates)
            .eq("nama", nama)
            .execute()
        )
        return res.data[0] if res.data else None

    def list_tugas(self, status: Optional[str] = None) -> list[dict[str, Any]]:
        q = self.client.table("tugas").select("*").order("tenggat")
        if status:
            q = q.eq("status", status)
        res = q.execute()
        return res.data or []

    def get_tugas(self, tugas_id: int) -> Optional[dict[str, Any]]:
        res = self.client.table("tugas").select("*").eq("id", int(tugas_id)).limit(1).execute()
        return res.data[0] if res.data else None

    def create_tugas(
        self,
        judul: str,
        tenggat: str,
        kesulitan: int,
        durasi_menit: int,
        prioritas: str,
        status: str = "belum",
    ) -> dict[str, Any]:
        now = utc_now_iso()
        payload = {
            "judul": judul,
            "tenggat": tenggat,
            "kesulitan": int(kesulitan),
            "durasi_menit": int(durasi_menit),
            "prioritas": prioritas,
            "status": status,
            "dibuat_pada": now,
            "diubah_pada": now,
        }
        res = self.client.table("tugas").insert(payload).execute()
        return res.data[0] if res.data else payload

    def update_tugas(self, tugas_id: int, fields: dict[str, Any]) -> Optional[dict[str, Any]]:
        allowed = {"judul", "tenggat", "kesulitan", "durasi_menit", "prioritas", "status"}
        updates = {k: v for k, v in fields.items() if k in allowed and v is not None}
        if not updates:
            return self.get_tugas(tugas_id)
        updates["diubah_pada"] = utc_now_iso()
        res = self.client.table("tugas").update(updates).eq("id", int(tugas_id)).execute()
        return res.data[0] if res.data else None

    def delete_tugas(self, tugas_id: int) -> bool:
        res = self.client.table("tugas").delete().eq("id", int(tugas_id)).execute()
        return bool(res.data)

    def list_pengingat(self, limit: int = 50) -> list[dict[str, Any]]:
        res = (
            self.client.table("pengingat")
            .select("*")
            .order("jadwal", desc=True)
            .limit(int(limit))
            .execute()
        )
        return res.data or []

    def create_pengingat(
        self, tugas_id: Optional[int], jenis: str, jadwal: str
    ) -> dict[str, Any]:
        payload = {"tugas_id": tugas_id, "jenis": jenis, "jadwal": jadwal}
        res = self.client.table("pengingat").insert(payload).execute()
        return res.data[0] if res.data else payload

    def respond_pengingat(
        self, pengingat_id: int, respons: str
    ) -> Optional[dict[str, Any]]:
        updates = {"respons": respons, "direspons_pada": utc_now_iso()}
        res = (
            self.client.table("pengingat")
            .update(updates)
            .eq("id", int(pengingat_id))
            .execute()
        )
        return res.data[0] if res.data else None

    def list_sesi_belajar(self, limit: int = 50) -> list[dict[str, Any]]:
        res = (
            self.client.table("sesi_belajar")
            .select("*")
            .order("mulai", desc=True)
            .limit(int(limit))
            .execute()
        )
        return res.data or []

    def get_active_sesi_belajar(self) -> Optional[dict[str, Any]]:
        res = (
            self.client.table("sesi_belajar")
            .select("*")
            .is_("selesai", "null")
            .order("mulai", desc=True)
            .limit(1)
            .execute()
        )
        return res.data[0] if res.data else None

    def start_sesi_belajar(self) -> dict[str, Any]:
        active = self.get_active_sesi_belajar()
        if active:
            return active
        res = self.client.table("sesi_belajar").insert({"mulai": utc_now_iso()}).execute()
        return res.data[0] if res.data else {}

    def stop_sesi_belajar(self, sesi_id: Optional[int] = None) -> Optional[dict[str, Any]]:
        if sesi_id is None:
            active = self.get_active_sesi_belajar()
            if not active:
                return None
            sesi_id = active["id"]
        res = (
            self.client.table("sesi_belajar")
            .update({"selesai": utc_now_iso()})
            .eq("id", int(sesi_id))
            .execute()
        )
        return res.data[0] if res.data else None

    def get_pengaturan(self) -> dict[str, Any]:
        res = self.client.table("pengaturan").select("*").eq("id", 1).limit(1).execute()
        return res.data[0] if res.data else {
            "id": 1,
            "jam_tidur": "22:30:00",
            "batas_suhu": 30.0,
            "jeda_tanpa_gerak": 10,
        }

    def update_pengaturan(self, fields: dict[str, Any]) -> dict[str, Any]:
        allowed = {"jam_tidur", "batas_suhu", "jeda_tanpa_gerak"}
        updates = {k: v for k, v in fields.items() if k in allowed and v is not None}
        if not updates:
            return self.get_pengaturan()
        updates["diubah_pada"] = utc_now_iso()
        res = self.client.table("pengaturan").update(updates).eq("id", 1).execute()
        return res.data[0] if res.data else self.get_pengaturan()


def get_repository(config: Config) -> BaseRepository:
    """Mengembalikan SupabaseRepository jika terkonfigurasi, atau SQLiteRepository."""
    if config.use_supabase:
        return SupabaseRepository(config.supabase_url, config.supabase_service_key)
    return SQLiteRepository(config.sqlite_path)

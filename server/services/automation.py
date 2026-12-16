"""Layanan otomasi aktuator (lampu/kipas) dan ekspresi wajah OLED Kubo."""

from __future__ import annotations

from datetime import datetime, time, timezone
from typing import Any, Optional

from server.db import BaseRepository
from server.services.priority import compute_hours_until_deadline, parse_iso_datetime


def evaluate_automation(repo: BaseRepository) -> dict[str, Any]:
    """Mengevaluasi aturan mode otomatis untuk kipas dan lampu berdasarkan sensor."""
    latest = repo.get_latest_sensor()
    settings = repo.get_pengaturan()
    actuators = {a["nama"]: a for a in repo.list_aktuator()}
    changes: list[dict[str, Any]] = []

    if not latest:
        return {"updated": False, "changes": changes}

    batas_suhu = float(settings.get("batas_suhu", 30.0))
    jeda_menit = int(settings.get("jeda_tanpa_gerak", 10))

    kipas = actuators.get("kipas")
    if kipas and kipas.get("mode") == "otomatis":
        suhu = float(latest["suhu"])
        target_kipas = bool(kipas["status"])
        if suhu >= batas_suhu:
            target_kipas = True
        elif suhu < batas_suhu - 1.0:
            target_kipas = False

        if target_kipas != bool(kipas["status"]):
            updated = repo.update_aktuator("kipas", status=target_kipas)
            if updated:
                changes.append(updated)

    lampu = actuators.get("lampu")
    if lampu and lampu.get("mode") == "otomatis":
        history = repo.get_sensor_history(limit=20)
        now = datetime.now(timezone.utc)
        recent_motion = False
        for item in history:
            try:
                ts = parse_iso_datetime(item["waktu"])
            except Exception:
                continue
            age_minutes = (now - ts).total_seconds() / 60.0
            if age_minutes <= jeda_menit and bool(item.get("gerak")):
                recent_motion = True
                break

        target_lampu = recent_motion
        if target_lampu != bool(lampu["status"]):
            updated = repo.update_aktuator("lampu", status=target_lampu)
            if updated:
                changes.append(updated)

    return {"updated": len(changes) > 0, "changes": changes}


def _is_sleep_time(jam_tidur_str: str, now_local: Optional[datetime] = None) -> bool:
    """Memeriksa apakah waktu lokal saat ini sudah melewati jam tidur."""
    now = now_local or datetime.now()
    parts = jam_tidur_str.split(":")
    hour = int(parts[0])
    minute = int(parts[1]) if len(parts) > 1 else 0
    sleep_t = time(hour, minute)
    current_t = now.time()
    if hour >= 18:
        return current_t >= sleep_t or current_t < time(5, 0)
    return sleep_t <= current_t < time(12, 0)


def compute_robot_status(
    repo: BaseRepository,
    timeout_minutes: int = 5,
    now_local: Optional[datetime] = None,
) -> dict[str, Any]:
    """Menghitung status koneksi robot dan ekspresi wajah OLED sesuai DESIGN.md."""
    latest = repo.get_latest_sensor()
    settings = repo.get_pengaturan()
    batas_suhu = float(settings.get("batas_suhu", 30.0))
    jam_tidur = str(settings.get("jam_tidur", "22:30:00"))

    terputus = False
    pesan_koneksi = "Terhubung"
    if not latest:
        terputus = True
        pesan_koneksi = "Robot belum mengirim data. Periksa daya dan WiFi."
    else:
        try:
            last_dt = parse_iso_datetime(latest["waktu"])
            diff_min = (datetime.now(timezone.utc) - last_dt).total_seconds() / 60.0
            if diff_min > timeout_minutes:
                terputus = True
                local_str = last_dt.astimezone().strftime("%H.%M")
                pesan_koneksi = (
                    f"Robot belum mengirim data sejak {local_str}. "
                    "Periksa daya dan WiFi."
                )
        except Exception:
            terputus = True
            pesan_koneksi = "Robot belum mengirim data. Periksa daya dan WiFi."

    # Tentukan ekspresi OLED berdasarkan prioritas kondisi
    ekspresi = {
        "kondisi": "Normal",
        "mata": "■ ■",
        "teks": "Siap menemani",
    }

    if latest and float(latest.get("suhu", 0.0)) >= batas_suhu:
        ekspresi = {
            "kondisi": "Kepanasan",
            "mata": "> <",
            "teks": "Kamar terlalu panas",
        }
    elif _is_sleep_time(jam_tidur, now_local=now_local):
        ekspresi = {
            "kondisi": "Mengantuk",
            "mata": "- -",
            "teks": "Sudah waktunya tidur",
        }
    else:
        pending_tasks = repo.list_tugas(status="belum")
        near_deadline = any(
            compute_hours_until_deadline(t["tenggat"]) <= 24 for t in pending_tasks
        )
        if near_deadline:
            ekspresi = {
                "kondisi": "Khawatir",
                "mata": "o o",
                "teks": "Tenggat sudah dekat",
            }
        elif not pending_tasks and len(repo.list_tugas()) > 0:
            ekspresi = {
                "kondisi": "Senang",
                "mata": "^ ^",
                "teks": "Tugas selesai!",
            }

    return {
        "terputus": terputus,
        "pesan_koneksi": pesan_koneksi,
        "ekspresi": ekspresi,
        "sensor_terakhir": latest,
    }

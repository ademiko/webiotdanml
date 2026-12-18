"""Layanan perintah suara (Whisper STT + pengenalan intent bahasa Indonesia)."""

from __future__ import annotations

from functools import lru_cache
from typing import Any

from server.db import BaseRepository


@lru_cache(maxsize=2)
def _get_whisper_model(model_name: str) -> Any:
    """Memuat model OpenAI Whisper secara lazy."""
    try:
        import whisper
    except ImportError as exc:
        raise RuntimeError(
            "Paket openai-whisper belum terpasang. Pasang dengan 'pip install openai-whisper'."
        ) from exc
    return whisper.load_model(model_name)


def transcribe_audio(file_path: str, model_name: str = "base") -> str:
    """Mentranskrip berkas audio menjadi teks bahasa Indonesia menggunakan Whisper."""
    model = _get_whisper_model(model_name)
    result = model.transcribe(file_path, language="id", fp16=False)
    return str(result.get("text", "")).strip()


def execute_voice_intent(repo: BaseRepository, text: str) -> dict[str, Any]:
    """Mengenali intent dari teks perintah suara dan mengeksekusi aksinya."""
    normalized = text.lower().strip()

    if "lampu" in normalized and any(w in normalized for w in ("nyala", "hidup", "buka")):
        data = repo.update_aktuator("lampu", status=True, mode="manual")
        return {
            "intent": "nyalakan_lampu",
            "teks": text,
            "balasan": "Baik, lampu dinyalakan.",
            "data": data,
        }

    if "lampu" in normalized and any(w in normalized for w in ("mati", "padam", "tutup")):
        data = repo.update_aktuator("lampu", status=False, mode="manual")
        return {
            "intent": "matikan_lampu",
            "teks": text,
            "balasan": "Baik, lampu dimatikan.",
            "data": data,
        }

    if "kipas" in normalized and any(w in normalized for w in ("nyala", "hidup", "buka")):
        data = repo.update_aktuator("kipas", status=True, mode="manual")
        return {
            "intent": "nyalakan_kipas",
            "teks": text,
            "balasan": "Baik, kipas dinyalakan.",
            "data": data,
        }

    if "kipas" in normalized and any(w in normalized for w in ("mati", "padam", "tutup")):
        data = repo.update_aktuator("kipas", status=False, mode="manual")
        return {
            "intent": "matikan_kipas",
            "teks": text,
            "balasan": "Baik, kipas dimatikan.",
            "data": data,
        }

    if "otomatis" in normalized:
        lampu = repo.update_aktuator("lampu", mode="otomatis")
        kipas = repo.update_aktuator("kipas", mode="otomatis")
        return {
            "intent": "mode_otomatis",
            "teks": text,
            "balasan": "Mode otomatis diaktifkan untuk lampu dan kipas.",
            "data": {"lampu": lampu, "kipas": kipas},
        }

    if "mulai belajar" in normalized or "pomodoro" in normalized:
        sesi = repo.start_sesi_belajar()
        return {
            "intent": "mulai_belajar",
            "teks": text,
            "balasan": "Sesi belajar dimulai. Semangat belajar!",
            "data": sesi,
        }

    if "selesai belajar" in normalized or "henti belajar" in normalized or "stop belajar" in normalized:
        sesi = repo.stop_sesi_belajar()
        balasan = (
            "Sesi belajar selesai dan sudah dicatat."
            if sesi
            else "Belum ada sesi belajar yang sedang berjalan."
        )
        return {
            "intent": "selesai_belajar",
            "teks": text,
            "balasan": balasan,
            "data": sesi,
        }

    if any(w in normalized for w in ("suhu", "kamar", "kondisi", "kelembapan", "kelembaban")):
        latest = repo.get_latest_sensor()
        if not latest:
            balasan = "Data sensor kamar belum tersedia."
        else:
            balasan = (
                f"Suhu kamar saat ini {latest['suhu']:.1f} derajat Celsius "
                f"dengan kelembapan {latest['kelembapan']:.0f} persen."
            )
        return {
            "intent": "cek_kondisi",
            "teks": text,
            "balasan": balasan,
            "data": latest,
        }

    if "tugas" in normalized or "jadwal" in normalized:
        tasks = repo.list_tugas(status="belum")
        if not tasks:
            balasan = "Belum ada tugas yang tersisa."
            nearest = None
        else:
            nearest = tasks[0]
            balasan = (
                f"Tugas terdekat adalah {nearest['judul']} "
                f"dengan prioritas {nearest['prioritas']}."
            )
        return {
            "intent": "tugas_terdekat",
            "teks": text,
            "balasan": balasan,
            "data": nearest,
        }

    return {
        "intent": "unknown",
        "teks": text,
        "balasan": "Maaf, perintah belum dikenali. Coba katakan nyalakan lampu atau cek suhu.",
        "data": None,
    }

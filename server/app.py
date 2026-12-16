"""Aplikasi Flask utama untuk Robot Asisten Meja (Kubo)."""

from __future__ import annotations

import os
import tempfile
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from flask import Flask, jsonify, request
from flask_cors import CORS

from server.config import Config
from server.db import BaseRepository, get_repository
from server.services.automation import compute_robot_status, evaluate_automation
from server.services.priority import PriorityPredictor, parse_iso_datetime
from server.services.voice import execute_voice_intent, transcribe_audio


def _error(message: str, status_code: int = 400):
    return jsonify({"error": message}), status_code


def _summarize_study_sessions(sessions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Menghitung total durasi belajar per hari dalam menit untuk halaman Riwayat."""
    daily_minutes: dict[str, float] = defaultdict(float)
    for item in sessions:
        mulai_str = item.get("mulai")
        selesai_str = item.get("selesai")
        if not mulai_str or not selesai_str:
            continue
        try:
            start_dt = parse_iso_datetime(mulai_str)
            end_dt = parse_iso_datetime(selesai_str)
            minutes = max(0.0, (end_dt - start_dt).total_seconds() / 60.0)
            day_key = start_dt.astimezone().strftime("%Y-%m-%d")
            daily_minutes[day_key] += minutes
        except Exception:
            continue

    return [
        {"tanggal": day, "total_menit": round(total, 1)}
        for day, total in sorted(daily_minutes.items(), reverse=True)
    ]


def create_app(
    config: Optional[Config] = None,
    repo: Optional[BaseRepository] = None,
) -> Flask:
    """Factory aplikasi Flask agar mudah diuji dan dijalankan."""
    cfg = config or Config()
    repository = repo or get_repository(cfg)
    predictor = PriorityPredictor(cfg.priority_model_path)

    web_dir = Path(__file__).resolve().parent.parent / "web"
    app = Flask(__name__, static_folder=str(web_dir), static_url_path="")
    CORS(app, origins=cfg.cors_origins)

    @app.get("/")
    def index():
        return app.send_static_file("index.html")

    @app.get("/api/health")
    def health():
        return jsonify(
            {
                "status": "ok",
                "database": repository.backend_name,
                "ml_model_loaded": predictor.has_ml_model,
            }
        )

    @app.post("/api/ml/reload")
    def reload_ml_model():
        loaded = predictor.reload()
        return jsonify({"ml_model_loaded": loaded, "path": str(predictor.model_path)})

    @app.get("/api/robot/status")
    def robot_status():
        status_data = compute_robot_status(
            repository, timeout_minutes=cfg.robot_timeout_minutes
        )
        return jsonify(status_data)

    @app.get("/api/sensor")
    def list_sensor():
        limit = request.args.get("limit", default=50, type=int)
        limit = max(1, min(limit, 500))
        history = repository.get_sensor_history(limit=limit)
        latest = history[0] if history else None
        return jsonify({"latest": latest, "history": history})

    @app.post("/api/sensor")
    def create_sensor():
        payload = request.get_json(silent=True) or {}
        required = ("suhu", "kelembapan", "cahaya")
        missing = [k for k in required if k not in payload]
        if missing:
            return _error(f"Field wajib tidak lengkap: {', '.join(missing)}")

        try:
            suhu = float(payload["suhu"])
            kelembapan = float(payload["kelembapan"])
            cahaya = float(payload["cahaya"])
            gerak = bool(payload.get("gerak", False))
        except (TypeError, ValueError):
            return _error("Format nilai sensor tidak valid")

        created = repository.insert_sensor(
            suhu=suhu,
            kelembapan=kelembapan,
            cahaya=cahaya,
            gerak=gerak,
            waktu=payload.get("waktu"),
        )
        automation = evaluate_automation(repository)
        return jsonify({"sensor": created, "automation": automation}), 201

    @app.get("/api/aktuator")
    def list_aktuator():
        return jsonify({"items": repository.list_aktuator()})

    @app.patch("/api/aktuator/<nama>")
    def update_aktuator(nama: str):
        if nama not in {"lampu", "kipas"}:
            return _error("Aktuator harus 'lampu' atau 'kipas'", 404)
        payload = request.get_json(silent=True) or {}
        status = payload.get("status")
        mode = payload.get("mode")
        if mode is not None and mode not in {"manual", "otomatis"}:
            return _error("Mode harus 'manual' atau 'otomatis'")
        if status is not None and not isinstance(status, bool):
            return _error("Status harus berupa boolean")

        updated = repository.update_aktuator(nama, status=status, mode=mode)
        if not updated:
            return _error("Aktuator tidak ditemukan", 404)
        return jsonify(updated)

    @app.post("/api/aktuator/<nama>/toggle")
    def toggle_aktuator(nama: str):
        if nama not in {"lampu", "kipas"}:
            return _error("Aktuator harus 'lampu' atau 'kipas'", 404)
        current = repository.get_aktuator(nama)
        if not current:
            return _error("Aktuator tidak ditemukan", 404)
        updated = repository.update_aktuator(
            nama, status=not bool(current["status"]), mode="manual"
        )
        return jsonify(updated)

    @app.get("/api/tugas")
    def list_tugas():
        status_filter = request.args.get("status")
        if status_filter and status_filter not in {"belum", "selesai"}:
            return _error("Filter status harus 'belum' atau 'selesai'")
        items = repository.list_tugas(status=status_filter)
        order = {"Tinggi": 0, "Sedang": 1, "Rendah": 2}
        items.sort(key=lambda x: (order.get(x.get("prioritas", "Sedang"), 1), x.get("tenggat", "")))
        return jsonify({"items": items})

    @app.post("/api/tugas")
    def create_tugas():
        payload = request.get_json(silent=True) or {}
        judul = str(payload.get("judul", "")).strip()
        tenggat = str(payload.get("tenggat", "")).strip()
        if not judul or not tenggat:
            return _error("Field 'judul' dan 'tenggat' wajib diisi")

        try:
            parse_iso_datetime(tenggat)
            kesulitan = int(payload.get("kesulitan", 2))
            durasi_menit = int(payload.get("durasi_menit", 60))
        except (TypeError, ValueError):
            return _error("Format tenggat, kesulitan, atau durasi_menit tidak valid")

        if not (1 <= kesulitan <= 5) or durasi_menit <= 0:
            return _error("Kesulitan harus 1-5 dan durasi_menit > 0")

        prioritas = payload.get("prioritas")
        metode = "manual"
        if prioritas not in {"Tinggi", "Sedang", "Rendah"}:
            pred = predictor.predict(tenggat, kesulitan, durasi_menit)
            prioritas = pred["prioritas"]
            metode = pred["metode"]

        created = repository.create_tugas(
            judul=judul,
            tenggat=tenggat,
            kesulitan=kesulitan,
            durasi_menit=durasi_menit,
            prioritas=prioritas,
            status="belum",
        )
        return jsonify({"tugas": created, "metode_prioritas": metode}), 201

    @app.patch("/api/tugas/<int:tugas_id>")
    def update_tugas(tugas_id: int):
        payload = request.get_json(silent=True) or {}
        if "status" in payload and payload["status"] not in {"belum", "selesai"}:
            return _error("Status tugas harus 'belum' atau 'selesai'")
        if "prioritas" in payload and payload["prioritas"] not in {
            "Tinggi",
            "Sedang",
            "Rendah",
        }:
            return _error("Prioritas harus 'Tinggi', 'Sedang', atau 'Rendah'")

        updated = repository.update_tugas(tugas_id, payload)
        if not updated:
            return _error("Tugas tidak ditemukan", 404)
        return jsonify(updated)

    @app.delete("/api/tugas/<int:tugas_id>")
    def delete_tugas(tugas_id: int):
        deleted = repository.delete_tugas(tugas_id)
        if not deleted:
            return _error("Tugas tidak ditemukan", 404)
        return jsonify({"deleted": True, "id": tugas_id})

    @app.post("/api/tugas/prioritas/recalculate")
    def recalculate_priorities():
        pending = repository.list_tugas(status="belum")
        updated_items = []
        for task in pending:
            pred = predictor.predict(
                task["tenggat"],
                int(task.get("kesulitan", 2)),
                int(task.get("durasi_menit", 60)),
            )
            if pred["prioritas"] != task.get("prioritas"):
                res = repository.update_tugas(
                    int(task["id"]), {"prioritas": pred["prioritas"]}
                )
                if res:
                    updated_items.append(res)
        return jsonify(
            {
                "checked": len(pending),
                "updated_count": len(updated_items),
                "updated": updated_items,
            }
        )

    @app.get("/api/pengingat")
    def list_pengingat():
        limit = request.args.get("limit", default=50, type=int)
        return jsonify({"items": repository.list_pengingat(limit=limit)})

    @app.post("/api/pengingat")
    def create_pengingat():
        payload = request.get_json(silent=True) or {}
        jenis = payload.get("jenis", "tugas")
        jadwal = payload.get("jadwal")
        if jenis not in {"tugas", "tidur"} or not jadwal:
            return _error("Field 'jenis' ('tugas'|'tidur') dan 'jadwal' wajib valid")
        created = repository.create_pengingat(
            tugas_id=payload.get("tugas_id"),
            jenis=jenis,
            jadwal=str(jadwal),
        )
        return jsonify(created), 201

    @app.post("/api/pengingat/<int:pengingat_id>/respond")
    def respond_pengingat(pengingat_id: int):
        payload = request.get_json(silent=True) or {}
        respons = payload.get("respons")
        if respons not in {"selesai", "tunda", "abaikan"}:
            return _error("Respons harus 'selesai', 'tunda', atau 'abaikan'")
        updated = repository.respond_pengingat(pengingat_id, respons)
        if not updated:
            return _error("Pengingat tidak ditemukan", 404)
        return jsonify(updated)

    @app.get("/api/sesi-belajar")
    def list_sesi_belajar():
        limit = request.args.get("limit", default=50, type=int)
        sessions = repository.list_sesi_belajar(limit=limit)
        active = repository.get_active_sesi_belajar()
        return jsonify(
            {
                "active": active,
                "items": sessions,
                "ringkasan_harian": _summarize_study_sessions(sessions),
            }
        )

    @app.post("/api/sesi-belajar/start")
    def start_sesi_belajar():
        session = repository.start_sesi_belajar()
        return jsonify(session), 201

    @app.post("/api/sesi-belajar/stop")
    def stop_sesi_belajar():
        payload = request.get_json(silent=True) or {}
        sesi_id = payload.get("id")
        session = repository.stop_sesi_belajar(sesi_id=sesi_id)
        if not session:
            return _error("Tidak ada sesi belajar yang aktif", 404)
        return jsonify(session)

    @app.get("/api/pengaturan")
    def get_pengaturan():
        return jsonify(repository.get_pengaturan())

    @app.patch("/api/pengaturan")
    def update_pengaturan():
        payload = request.get_json(silent=True) or {}
        if "batas_suhu" in payload:
            try:
                float(payload["batas_suhu"])
            except (TypeError, ValueError):
                return _error("batas_suhu harus berupa angka")
        if "jeda_tanpa_gerak" in payload:
            try:
                if int(payload["jeda_tanpa_gerak"]) < 1:
                    return _error("jeda_tanpa_gerak minimal 1 menit")
            except (TypeError, ValueError):
                return _error("jeda_tanpa_gerak harus berupa bilangan bulat")
        if "jam_tidur" in payload:
            try:
                datetime.strptime(str(payload["jam_tidur"])[:5], "%H:%M")
            except ValueError:
                return _error("jam_tidur harus berformat HH:MM atau HH:MM:SS")

        updated = repository.update_pengaturan(payload)
        return jsonify(updated)

    @app.post("/api/voice/intent")
    def voice_intent():
        payload = request.get_json(silent=True) or {}
        teks = str(payload.get("teks", "")).strip()
        if not teks:
            return _error("Field 'teks' wajib diisi")
        result = execute_voice_intent(repository, teks)
        return jsonify(result)

    @app.post("/api/voice/command")
    def voice_command():
        if "audio" not in request.files:
            return _error("Berkas 'audio' tidak ditemukan pada request")
        audio_file = request.files["audio"]
        suffix = Path(audio_file.filename or "audio.wav").suffix or ".wav"
        tmp_path: Optional[str] = None
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                tmp_path = tmp.name
                audio_file.save(tmp_path)
            transcript = transcribe_audio(tmp_path, model_name=cfg.whisper_model)
            result = execute_voice_intent(repository, transcript)
            return jsonify(result)
        except RuntimeError as exc:
            return _error(str(exc), 501)
        finally:
            if tmp_path and os.path.exists(tmp_path):
                os.remove(tmp_path)

    return app


if __name__ == "__main__":
    config = Config()
    application = create_app(config=config)
    application.run(
        host=config.flask_host,
        port=config.flask_port,
        debug=config.flask_debug,
    )

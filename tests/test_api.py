"""Unit test untuk backend Flask Robot Asisten Meja (Kubo)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from server.app import create_app
from server.config import Config
from server.db import SQLiteRepository


@pytest.fixture()
def client():
    repo = SQLiteRepository(":memory:")
    cfg = Config(sqlite_path=":memory:", priority_model_path="nonexistent.joblib")
    app = create_app(config=cfg, repo=repo)
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


def test_health(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.get_json()
    assert data["status"] == "ok"
    assert data["database"] == "sqlite"


def test_frontend_served(client):
    res = client.get("/")
    assert res.status_code == 200
    assert b"Kubo" in res.data


def test_sensor_and_automation_kipas(client):
    # Aktifkan mode otomatis untuk kipas
    res = client.patch("/api/aktuator/kipas", json={"mode": "otomatis"})
    assert res.status_code == 200

    # Kirim suhu tinggi (>= batas_suhu default 30.0)
    res = client.post(
        "/api/sensor",
        json={"suhu": 32.5, "kelembapan": 68.0, "cahaya": 350.0, "gerak": True},
    )
    assert res.status_code == 201
    payload = res.get_json()
    assert payload["automation"]["updated"] is True

    # Pastikan kipas menyala dan ekspresi robot Kepanasan
    act = client.get("/api/aktuator").get_json()["items"]
    kipas = next(item for item in act if item["nama"] == "kipas")
    assert kipas["status"] is True

    status = client.get("/api/robot/status").get_json()
    assert status["terputus"] is False
    assert status["ekspresi"]["kondisi"] == "Kepanasan"
    assert status["ekspresi"]["mata"] == "> <"


def test_actuator_toggle_and_validation(client):
    res = client.post("/api/aktuator/lampu/toggle")
    assert res.status_code == 200
    assert res.get_json()["status"] is True

    res_404 = client.post("/api/aktuator/ac/toggle")
    assert res_404.status_code == 404


def test_tugas_crud_and_priority(client):
    soon = (datetime.now(timezone.utc) + timedelta(hours=10)).isoformat()
    res = client.post(
        "/api/tugas",
        json={
            "judul": "Laporan IoT",
            "tenggat": soon,
            "kesulitan": 4,
            "durasi_menit": 120,
        },
    )
    assert res.status_code == 201
    created = res.get_json()["tugas"]
    assert created["prioritas"] == "Tinggi"

    tugas_id = created["id"]
    res_list = client.get("/api/tugas?status=belum")
    assert res_list.status_code == 200
    assert len(res_list.get_json()["items"]) == 1

    res_patch = client.patch(f"/api/tugas/{tugas_id}", json={"status": "selesai"})
    assert res_patch.status_code == 200
    assert res_patch.get_json()["status"] == "selesai"

    res_del = client.delete(f"/api/tugas/{tugas_id}")
    assert res_del.status_code == 200
    assert res_del.get_json()["deleted"] is True


def test_pengingat_and_sesi_belajar(client):
    jadwal = datetime.now(timezone.utc).isoformat()
    res_rem = client.post(
        "/api/pengingat", json={"jenis": "tidur", "jadwal": jadwal}
    )
    assert res_rem.status_code == 201
    rem_id = res_rem.get_json()["id"]

    res_resp = client.post(
        f"/api/pengingat/{rem_id}/respond", json={"respons": "selesai"}
    )
    assert res_resp.status_code == 200
    assert res_resp.get_json()["respons"] == "selesai"

    res_start = client.post("/api/sesi-belajar/start")
    assert res_start.status_code == 201
    assert res_start.get_json()["selesai"] is None

    res_stop = client.post("/api/sesi-belajar/stop", json={})
    assert res_stop.status_code == 200
    assert res_stop.get_json()["selesai"] is not None

    res_list = client.get("/api/sesi-belajar")
    assert res_list.status_code == 200
    assert len(res_list.get_json()["items"]) == 1


def test_pengaturan_and_voice_intent(client):
    res = client.patch(
        "/api/pengaturan",
        json={"jam_tidur": "23:00", "batas_suhu": 29.5, "jeda_tanpa_gerak": 15},
    )
    assert res.status_code == 200
    assert res.get_json()["batas_suhu"] == 29.5

    voice = client.post("/api/voice/intent", json={"teks": "tolong nyalakan lampu"})
    assert voice.status_code == 200
    data = voice.get_json()
    assert data["intent"] == "nyalakan_lampu"
    assert data["data"]["status"] is True


def test_ml_joblib_prediction_and_reload():
    from pathlib import Path

    model_file = Path("ml/priority_rf.joblib")
    assert model_file.exists()

    repo = SQLiteRepository(":memory:")
    cfg = Config(sqlite_path=":memory:", priority_model_path=str(model_file))
    app = create_app(config=cfg, repo=repo)
    app.config["TESTING"] = True

    with app.test_client() as test_client:
        health = test_client.get("/api/health").get_json()
        assert health["ml_model_loaded"] is True

        reload_res = test_client.post("/api/ml/reload")
        assert reload_res.status_code == 200
        assert reload_res.get_json()["ml_model_loaded"] is True

        soon = (datetime.now(timezone.utc) + timedelta(hours=8)).isoformat()
        res = test_client.post(
            "/api/tugas",
            json={
                "judul": "Tugas Colab ML",
                "tenggat": soon,
                "kesulitan": 4,
                "durasi_menit": 90,
            },
        )
        assert res.status_code == 201
        assert res.get_json()["metode_prioritas"] == "random_forest"

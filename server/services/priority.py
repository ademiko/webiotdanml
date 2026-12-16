"""Layanan penentuan prioritas tugas: aturan manual dan Random Forest."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional


def parse_iso_datetime(value: str) -> datetime:
    """Mengubah string ISO-8601 (termasuk akhiran 'Z') menjadi datetime UTC."""
    normalized = value.strip()
    if normalized.endswith("Z"):
        normalized = normalized[:-1] + "+00:00"
    dt = datetime.fromisoformat(normalized)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def compute_hours_until_deadline(
    tenggat: str, now: Optional[datetime] = None
) -> float:
    """Menghitung sisa jam menuju tenggat tugas."""
    ref = now or datetime.now(timezone.utc)
    deadline = parse_iso_datetime(tenggat)
    return (deadline - ref).total_seconds() / 3600.0


def rule_based_priority(
    hours_left: float, kesulitan: int, durasi_menit: int
) -> str:
    """Aturan manual penentuan prioritas tugas sebagai baseline dan fallback."""
    if hours_left <= 24 or (hours_left <= 48 and kesulitan >= 4):
        return "Tinggi"
    if hours_left <= 72 or kesulitan >= 3 or durasi_menit >= 120:
        return "Sedang"
    return "Rendah"


class PriorityPredictor:
    """Prediktor prioritas tugas menggunakan Random Forest dengan fallback aturan manual."""

    def __init__(self, model_path: str) -> None:
        self.model_path = Path(model_path)
        self._model: Any = None
        self._load_model()

    def _load_model(self) -> None:
        if not self.model_path.exists():
            return
        try:
            import joblib

            self._model = joblib.load(self.model_path)
        except Exception:
            self._model = None

    @property
    def has_ml_model(self) -> bool:
        return self._model is not None

    def predict(
        self, tenggat: str, kesulitan: int, durasi_menit: int
    ) -> dict[str, str]:
        """Memprediksi label prioritas ('Tinggi', 'Sedang', 'Rendah') beserta metodenya."""
        hours_left = compute_hours_until_deadline(tenggat)
        if self._model is not None:
            try:
                features = [[hours_left, int(kesulitan), int(durasi_menit)]]
                label = str(self._model.predict(features)[0])
                if label in {"Tinggi", "Sedang", "Rendah"}:
                    return {"prioritas": label, "metode": "random_forest"}
            except Exception:
                pass

        return {
            "prioritas": rule_based_priority(hours_left, kesulitan, durasi_menit),
            "metode": "rule_based",
        }

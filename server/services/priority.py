"""Layanan penentuan prioritas tugas: aturan manual dan Random Forest (.joblib dari Colab/lokal)."""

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
    """Prediktor prioritas tugas menggunakan model .joblib (Colab/lokal) dengan fallback aturan manual."""

    def __init__(self, model_path: str) -> None:
        self.model_path = Path(model_path)
        self._model: Any = None
        self._label_encoder: Any = None
        self._custom_tree: Optional[dict[str, Any]] = None
        self._load_model()

    def _load_model(self) -> None:
        if not self.model_path.exists():
            self._model = None
            self._label_encoder = None
            self._custom_tree = None
            return
        try:
            import joblib

            loaded = joblib.load(self.model_path)
            if isinstance(loaded, dict) and "tree" in loaded and "fitur" in loaded:
                self._custom_tree = loaded
                self._model = None
                self._label_encoder = None
            elif isinstance(loaded, dict):
                self._model = loaded.get("model") or loaded.get("classifier")
                self._label_encoder = loaded.get("label_encoder")
                self._custom_tree = None
            else:
                self._model = loaded
                self._label_encoder = None
                self._custom_tree = None
        except Exception:
            self._model = None
            self._label_encoder = None
            self._custom_tree = None

    def reload(self) -> bool:
        """Memuat ulang file .joblib dari disk (berguna setelah mengganti file dari Colab)."""
        self._load_model()
        return self.has_ml_model

    @property
    def has_ml_model(self) -> bool:
        return self._model is not None or self._custom_tree is not None

    def _predict_custom_tree(
        self, hours_left: float, kesulitan: int, durasi_menit: int, sks: int = 3
    ) -> Optional[str]:
        if not self._custom_tree:
            return None

        feature_map = {
            "time_to_deadline": max(1, int(round(hours_left))),
            "difficulty": int(kesulitan),
            "est_duration": max(1, int(round(durasi_menit / 60.0))),
            "sks": int(sks),
        }
        fitur_list = self._custom_tree.get("fitur", [])
        node: Any = self._custom_tree.get("tree")

        while isinstance(node, dict) and node:
            feat_idx = next(iter(node))
            branches = node[feat_idx]
            if not isinstance(branches, dict) or not branches:
                return None
            feat_name = fitur_list[feat_idx] if feat_idx < len(fitur_list) else ""
            val = feature_map.get(feat_name, 1)
            if val in branches:
                node = branches[val]
            else:
                nearest_key = min(branches.keys(), key=lambda k: abs(k - val))
                node = branches[nearest_key]

        label_dict = self._custom_tree.get("kamus", {}).get("label", {})
        inv_labels = {v: k for k, v in label_dict.items()}
        label = inv_labels.get(node, str(node))
        return label if label in {"Tinggi", "Sedang", "Rendah"} else None

    def _prepare_features(
        self, hours_left: float, kesulitan: int, durasi_menit: int, sks: int = 3
    ) -> Any:
        feature_names = getattr(self._model, "feature_names_in_", None)
        if feature_names is not None:
            names = list(feature_names)
            feature_map = {
                "time_to_deadline": max(1.0, float(round(hours_left))),
                "difficulty": int(kesulitan),
                "est_duration": max(1.0, float(round(durasi_menit / 60.0))),
                "sks": int(sks),
            }
            if all(n in feature_map for n in names):
                values = [[feature_map[n] for n in names]]
            else:
                values = [[float(hours_left), int(kesulitan), int(durasi_menit)]]
            try:
                import pandas as pd

                return pd.DataFrame(values, columns=names)
            except Exception:
                return values
        return [[float(hours_left), int(kesulitan), int(durasi_menit)]]

    def predict(
        self, tenggat: str, kesulitan: int, durasi_menit: int, sks: int = 3
    ) -> dict[str, str]:
        """Memprediksi label prioritas ('Tinggi', 'Sedang', 'Rendah') beserta metodenya."""
        hours_left = compute_hours_until_deadline(tenggat)
        if self._custom_tree is not None:
            try:
                label = self._predict_custom_tree(
                    hours_left, kesulitan, durasi_menit, sks=sks
                )
                if label is not None:
                    return {"prioritas": label, "metode": "decision_tree"}
            except Exception:
                pass

        if self._model is not None:
            try:
                features = self._prepare_features(
                    hours_left, kesulitan, durasi_menit, sks=sks
                )
                raw_pred = self._model.predict(features)[0]
                if self._label_encoder is not None:
                    raw_pred = self._label_encoder.inverse_transform([raw_pred])[0]
                label = str(raw_pred)
                if label in {"Tinggi", "Sedang", "Rendah"}:
                    model_name = type(self._model).__name__.lower()
                    metode = (
                        "decision_tree"
                        if "decisiontree" in model_name
                        else "random_forest"
                    )
                    return {"prioritas": label, "metode": metode}
            except Exception:
                pass

        return {
            "prioritas": rule_based_priority(hours_left, kesulitan, durasi_menit),
            "metode": "rule_based",
        }

"""Skrip pelatihan model Random Forest untuk prioritas tugas Kubo."""

from __future__ import annotations

import csv
import random
from pathlib import Path

import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split

from server.services.priority import rule_based_priority

ML_DIR = Path(__file__).resolve().parent
DATASET_PATH = ML_DIR / "dataset_tugas.csv"
MODEL_PATH = ML_DIR / "priority_rf.joblib"


def generate_dataset(n_samples: int = 360, seed: int = 42) -> list[dict[str, object]]:
    """Membuat dataset sintetis awal tugas mahasiswa."""
    rng = random.Random(seed)
    rows: list[dict[str, object]] = []
    for _ in range(n_samples):
        hours_left = round(rng.uniform(2.0, 240.0), 1)
        kesulitan = rng.randint(1, 5)
        durasi_menit = rng.choice([30, 45, 60, 90, 120, 150, 180, 240])
        prioritas = rule_based_priority(hours_left, kesulitan, durasi_menit)
        rows.append(
            {
                "sisa_jam": hours_left,
                "kesulitan": kesulitan,
                "durasi_menit": durasi_menit,
                "prioritas": prioritas,
            }
        )
    return rows


def save_dataset(rows: list[dict[str, object]], path: Path = DATASET_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f, fieldnames=["sisa_jam", "kesulitan", "durasi_menit", "prioritas"]
        )
        writer.writeheader()
        writer.writerows(rows)


def train_model(rows: list[dict[str, object]], model_path: Path = MODEL_PATH) -> float:
    features = [
        [float(r["sisa_jam"]), int(r["kesulitan"]), int(r["durasi_menit"])]
        for r in rows
    ]
    labels = [str(r["prioritas"]) for r in rows]

    x_train, x_test, y_train, y_test = train_test_split(
        features, labels, test_size=0.2, random_state=42, stratify=labels
    )
    clf = RandomForestClassifier(n_estimators=100, random_state=42)
    clf.fit(x_train, y_train)
    acc = float(accuracy_score(y_test, clf.predict(x_test)))

    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(clf, model_path)
    return acc


if __name__ == "__main__":
    data = generate_dataset()
    save_dataset(data)
    accuracy = train_model(data)
    print(f"Dataset disimpan ke: {DATASET_PATH}")
    print(f"Model Random Forest disimpan ke: {MODEL_PATH} (akurasi uji: {accuracy:.2%})")

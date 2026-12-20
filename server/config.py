"""Konfigurasi server Flask untuk Robot Asisten Meja (Kubo)."""

import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent

load_dotenv(PROJECT_ROOT / ".env")
load_dotenv(BASE_DIR / ".env")


@dataclass(frozen=True)
class Config:
    """Konfigurasi aplikasi yang dimuat dari environment variables."""

    supabase_url: str = os.getenv("SUPABASE_URL", "").strip()
    supabase_service_key: str = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()
    sqlite_path: str = os.getenv(
        "SQLITE_PATH", str(BASE_DIR / "data" / "kubo_local.db")
    )
    flask_host: str = os.getenv("FLASK_HOST", "0.0.0.0")
    flask_port: int = int(os.getenv("FLASK_PORT", "5000"))
    flask_debug: bool = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    cors_origins: str = os.getenv("CORS_ORIGINS", "*")
    whisper_model: str = os.getenv("WHISPER_MODEL", "base")
    priority_model_path: str = os.getenv(
        "PRIORITY_MODEL_PATH", str(PROJECT_ROOT / "ml" / "model_robot_sklearn.joblib")
    )
    robot_timeout_minutes: int = int(os.getenv("ROBOT_TIMEOUT_MINUTES", "5"))

    @property
    def use_supabase(self) -> bool:
        """Gunakan Supabase jika URL dan service role key tersedia."""
        return bool(self.supabase_url and self.supabase_service_key)

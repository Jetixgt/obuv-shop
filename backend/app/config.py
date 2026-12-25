"""Настройки приложения. Секреты читаются из backend/.env, в коде их нет."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "uploads"


def _load_env(path: Path) -> None:
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip())


def _required(name: str) -> str:
    value = os.environ.get(name, "")
    if not value:
        raise RuntimeError(f"Не задан параметр {name}. Заполните файл backend/.env")
    return value


_load_env(BASE_DIR / ".env")

DB_SERVER = os.environ.get("DB_SERVER", "127.0.0.1")
DB_PORT = os.environ.get("DB_PORT", "1433")
DB_NAME = os.environ.get("DB_NAME", "ShoeStore")
DB_USER = _required("DB_USER")
DB_PASSWORD = _required("DB_PASSWORD")

JWT_SECRET = _required("JWT_SECRET")
JWT_MINUTES = int(os.environ.get("JWT_MINUTES", "60"))
CORS_ORIGIN = os.environ.get("CORS_ORIGIN", "http://localhost:5173")

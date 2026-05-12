from __future__ import annotations

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


def _resolve_backend_path(value: str | Path) -> Path:
    """Resuelve rutas relativas tomando como base la carpeta backend/."""
    path = Path(value)
    if path.is_absolute():
        return path
    return BASE_DIR / path


class Settings(BaseSettings):
    """Configuración central de la app.

    Todo se configura desde backend/.env. El frontend nunca guarda secretos.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "ClaritaHG Sodera"
    env: str = "local"
    app_enabled: bool = True

    # Se mantiene SECRET_KEY por compatibilidad con el código actual y AUTH_SECRET
    # para que sea parecido al esquema de tu otra app.
    auth_secret: str = "cambia-esto-por-un-texto-largo-random"
    secret_key: str = "cambia-esto-por-un-texto-largo-random"

    storage_dir: str = "./storage"
    database_url: str = "sqlite:///./storage/sodera.sqlite3"
    max_recent_jobs: int = 100

    # Local + Render/ngrok
    public_backend_url: str = "https://claritahg.ngrok.app"
    cors_origins: str = (
        "https://claritahg-frontend.onrender.com,"
        "https://claritahg.ngrok.app,"
        "http://localhost:5173,"
        "http://127.0.0.1:5173,"
        "http://localhost:8010,"
        "http://127.0.0.1:8010"
    )
    cors_allow_all: bool = False
    cors_origin_regex: str | None = None

    token_expire_minutes: int = 1440
    default_locale: str = "es-AR"
    default_timezone: str = "America/Argentina/Buenos_Aires"

    google_credentials_file: str = "./storage/private/google_oauth_client.json"
    google_token_file: str = "./storage/private/google_token.json"

    @property
    def jwt_secret(self) -> str:
        # Si en .env completaste AUTH_SECRET, se usa como prioridad.
        return self.auth_secret or self.secret_key


settings = Settings()

STORAGE_DIR = _resolve_backend_path(settings.storage_dir)
PRIVATE_DIR = STORAGE_DIR / "private"
CREDENTIALS_DIR = STORAGE_DIR / "credentials"  # compatibilidad con versiones anteriores
BACKUPS_DIR = STORAGE_DIR / "backups"
LOGS_DIR = STORAGE_DIR / "logs"
GOOGLE_CREDENTIALS_PATH = _resolve_backend_path(settings.google_credentials_file)
GOOGLE_TOKEN_PATH = _resolve_backend_path(settings.google_token_file)

for directory in [
    STORAGE_DIR,
    PRIVATE_DIR,
    CREDENTIALS_DIR,
    BACKUPS_DIR,
    LOGS_DIR,
    GOOGLE_CREDENTIALS_PATH.parent,
    GOOGLE_TOKEN_PATH.parent,
]:
    directory.mkdir(parents=True, exist_ok=True)


def cors_list() -> list[str]:
    return [x.strip() for x in settings.cors_origins.split(",") if x.strip()]

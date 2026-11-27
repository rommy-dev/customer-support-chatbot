"""Configuration centralisée du backend, lue depuis le fichier .env à la racine du projet."""

from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Base de données
    database_url: str = "sqlite:///backend/db/chatbot.sqlite"

    # Services externes
    rasa_url: str = "http://localhost:5005"
    rasa_timeout_seconds: float = 10.0
    faq_path: Path = Path("knowledge_base/faq.json")
    cors_origins: str = "http://localhost:5173"

    # Règles métier
    fallback_threshold: float = 0.4
    session_timeout_minutes: int = 15

    # Authentification (JWT)
    jwt_secret: str = "change-me"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 480

    # Fuseau horaire de toutes les dates du projet (GMT+3, sans heure d'été)
    timezone: str = "Indian/Antananarivo"

    @field_validator("database_url")
    @classmethod
    def _resolve_sqlite_path(cls, value: str) -> str:
        """Rend absolu le chemin d'une base SQLite, quel que soit le dossier de lancement."""
        url = make_url(value)
        database = url.database
        if (
            url.get_backend_name() == "sqlite"
            and database
            and database != ":memory:"
            and not Path(database).is_absolute()
        ):
            url = url.set(database=str(PROJECT_ROOT / database))
        return url.render_as_string(hide_password=False)

    @field_validator("faq_path")
    @classmethod
    def _resolve_faq_path(cls, value: Path) -> Path:
        return value if value.is_absolute() else PROJECT_ROOT / value

    @property
    def tz(self) -> ZoneInfo:
        return ZoneInfo(self.timezone)

    @property
    def cors_origins_list(self) -> list[str]:
        """CORS_ORIGINS accepte plusieurs origines séparées par des virgules."""
        origins = (origin.strip() for origin in self.cors_origins.split(","))
        return [origin for origin in origins if origin]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

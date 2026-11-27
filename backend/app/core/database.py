"""Connexion SQLAlchemy 2.0 : engine, fabrique de sessions et classe de base des modèles."""

from datetime import datetime
from enum import StrEnum

from sqlalchemy import DateTime, Enum, MetaData, create_engine, event
from sqlalchemy.engine import Dialect, Engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.types import TypeDecorator

from app.core.config import settings

# Noms de contraintes stables : indispensables pour qu'Alembic puisse
# modifier ou supprimer une contrainte sous SQLite (mode batch).
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

is_sqlite = settings.database_url.startswith("sqlite")

engine = create_engine(
    settings.database_url,
    # SQLite refuse par défaut qu'une connexion change de thread (FastAPI en utilise plusieurs).
    connect_args={"check_same_thread": False} if is_sqlite else {},
)


@event.listens_for(Engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:
    """SQLite n'applique les clés étrangères que si on le demande à chaque connexion."""
    if is_sqlite:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


def now() -> datetime:
    """Heure courante dans le fuseau du projet (GMT+3)."""
    return datetime.now(settings.tz)


class TZDateTime(TypeDecorator[datetime]):
    """Date stockée en heure GMT+3 dans SQLite, relue avec son fuseau (+03:00)."""

    impl = DateTime
    cache_ok = True

    def process_bind_param(
        self, value: datetime | None, dialect: Dialect
    ) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is not None:  # convertit toute date « aware » en GMT+3
            value = value.astimezone(settings.tz)
        return value.replace(tzinfo=None)

    def process_result_value(
        self, value: datetime | None, dialect: Dialect
    ) -> datetime | None:
        return value.replace(tzinfo=settings.tz) if value is not None else None


def str_enum(enum_cls: type[StrEnum], name: str, length: int = 20) -> Enum:
    """Colonne d'énumération portable : VARCHAR + contrainte CHECK sur les valeurs (SQLite)."""
    return Enum(
        enum_cls,
        name=name,
        native_enum=False,
        create_constraint=True,
        values_callable=lambda members: [member.value for member in members],
        length=length,
    )

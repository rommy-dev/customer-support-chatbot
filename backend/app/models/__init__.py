"""Importer ici chaque modèle pour qu'il soit enregistré dans Base.metadata (utilisé par Alembic)."""

from app.models.user import User, UserRole

__all__ = ["User", "UserRole"]

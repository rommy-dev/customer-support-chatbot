"""Schémas Pydantic des routes réservées à l'administrateur."""

from app.models.user import UserRole
from app.schemas.auth import RegisterRequest


class AdminUserCreate(RegisterRequest):
    """Création d'un compte par un admin : contrairement à l'inscription, le rôle est libre."""

    role: UserRole
    is_available: bool = False

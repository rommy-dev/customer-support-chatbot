"""Schémas Pydantic exposés par l'API pour un utilisateur."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr

from app.models.user import UserRole


class UserSummary(BaseModel):
    """Identité minimale affichée dans une conversation (client, agent)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    role: UserRole


class UserRead(BaseModel):
    """Profil public"""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    role: UserRole
    is_available: bool
    is_active: bool
    created_at: datetime

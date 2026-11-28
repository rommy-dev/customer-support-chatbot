"""Schémas Pydantic des routes réservées à l'administrateur."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict

from app.events.types import ActorRole
from app.models.user import UserRole
from app.schemas.auth import RegisterRequest
from app.schemas.user import UserSummary


class AdminUserCreate(RegisterRequest):
    """Création d'un compte par un admin : contrairement à l'inscription, le rôle est libre."""

    role: UserRole
    is_available: bool = False


class ConversationEventRead(BaseModel):
    """Une ligne du journal des conversations (RM5)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    conversation_id: int
    type: str
    actor_role: ActorRole
    # `null` pour le système, ou si le compte a été supprimé.
    actor: UserSummary | None
    payload: dict[str, Any]
    created_at: datetime

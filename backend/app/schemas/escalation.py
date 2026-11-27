"""Schémas Pydantic des escalades et de la disponibilité des agents."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.escalation import EscalationStatus
from app.schemas.conversation import ConversationRead
from app.schemas.user import UserRead, UserSummary


class EscalationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    reason: str
    status: EscalationStatus
    agent: UserSummary | None
    conversation: ConversationRead
    created_at: datetime
    assigned_at: datetime | None
    resolved_at: datetime | None


class AvailabilityUpdate(BaseModel):
    is_available: bool


class AgentRead(UserRead):
    """Agent avec sa charge actuelle (critère d'affectation RM2)."""

    active_conversations: int

"""Schémas Pydantic des conversations et des messages."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.domain.state_machine import ConversationState
from app.models.message import MessageSender
from app.schemas.user import UserSummary


class QuickReplyRead(BaseModel):
    """Bouton de réponse rapide ; son `payload` est envoyé comme message s'il est cliqué."""

    title: str
    payload: str


class MessageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    conversation_id: int
    sender: MessageSender
    content: str
    intent: str | None
    confidence: float | None
    buttons: list[QuickReplyRead]
    created_at: datetime

    @field_validator("buttons", mode="before")
    @classmethod
    def _no_buttons(cls, value: object) -> object:
        return [] if value is None else value


class MessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=2000)

    @field_validator("content")
    @classmethod
    def _strip_content(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Le message ne peut pas être vide")
        return value


class ConversationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    state: ConversationState
    is_active: bool
    fallback_count: int
    satisfaction: int | None
    client: UserSummary
    agent: UserSummary | None
    started_at: datetime
    last_activity_at: datetime
    ended_at: datetime | None
    # Première question écrite par le client, pour reconnaître la conversation.
    preview: str | None = None


class ConversationDetail(ConversationRead):
    """Conversation avec son historique (reprise d'une conversation, RM4)."""

    messages: list[MessageRead]


class FeedbackCreate(BaseModel):
    satisfaction: int = Field(ge=1, le=5)

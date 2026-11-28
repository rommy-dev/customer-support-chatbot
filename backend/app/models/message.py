"""Modèle Message : un énoncé d'une conversation, avec l'intention NLU pour les messages du client."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, CheckConstraint, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, TZDateTime, now, str_enum

if TYPE_CHECKING:
    from app.models.conversation import Conversation


class MessageSender(StrEnum):
    CLIENT = "client"
    BOT = "bot"
    AGENT = "agent"
    SYSTEM = "system"  # ex. « Un agent va vous répondre »


class Message(Base):
    __tablename__ = "messages"
    __table_args__ = (
        CheckConstraint(
            "confidence IS NULL OR (confidence >= 0 AND confidence <= 1)",
            name="confidence_range",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    conversation_id: Mapped[int] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE"), index=True
    )
    sender: Mapped[MessageSender] = mapped_column(
        str_enum(MessageSender, "message_sender")
    )
    content: Mapped[str] = mapped_column(Text)
    # Renseignés pour les messages du client analysés par Rasa (statistiques, RM1).
    intent: Mapped[str | None] = mapped_column(String(100), index=True)
    confidence: Mapped[float | None]
    # Réponses rapides proposées par le bot : [{"title": ..., "payload": ...}].
    buttons: Mapped[list[dict[str, Any]] | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(TZDateTime(), default=now)

    conversation: Mapped[Conversation] = relationship(back_populates="messages")

    def __repr__(self) -> str:
        return f"<Message id={self.id} conversation={self.conversation_id} sender={self.sender}>"

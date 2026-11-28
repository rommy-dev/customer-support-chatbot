"""Modèle ConversationEvent : le journal des conversations (RM5), une ligne par événement du bus."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, TZDateTime, now, str_enum
from app.events.types import ActorRole, Event
from app.models.user import User

if TYPE_CHECKING:
    from app.models.conversation import Conversation


class ConversationEvent(Base):
    __tablename__ = "conversation_events"
    __table_args__ = (
        # Chronologie d'une conversation (écran « journal » de l'admin).
        Index(
            "ix_conversation_events_conversation_created",
            "conversation_id",
            "created_at",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    conversation_id: Mapped[int] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE")
    )
    # Texte libre et non énumération : ajouter un type d'événement ne demande pas de migration.
    type: Mapped[str] = mapped_column(String(50), index=True)
    actor_role: Mapped[ActorRole] = mapped_column(str_enum(ActorRole, "actor_role"))
    actor_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    # `data` de l'événement ; pour une transition : {"from": ..., "to": ..., "trigger": ...}.
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(TZDateTime(), default=now)

    conversation: Mapped[Conversation] = relationship(back_populates="events")
    actor: Mapped[User | None] = relationship()

    @classmethod
    def from_event(cls, event: Event) -> ConversationEvent:
        """Ligne de journal d'un événement du bus (utilisé par l'abonné « journal », tâche 2.7)."""
        if not event.is_journaled:
            raise ValueError(f"L'événement {event.type.value} n'est pas journalisé")
        return cls(
            conversation_id=event.conversation_id,
            type=event.type.value,
            actor_role=event.actor_role,
            actor_id=event.actor_id,
            payload=dict(event.data),
            created_at=event.ts,
        )

    def __repr__(self) -> str:
        return f"<ConversationEvent id={self.id} conversation={self.conversation_id} type={self.type}>"

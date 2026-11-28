"""Modèle Conversation : échange entre un client et le service client, piloté par la machine à états."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Index, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, TZDateTime, now, str_enum
from app.domain.state_machine import ACTIVE_STATES, ConversationState
from app.domain.state_machine import is_active as state_is_active
from app.models.user import User

if TYPE_CHECKING:
    from app.models.conversation_event import ConversationEvent
    from app.models.escalation import Escalation
    from app.models.message import Message

_ACTIVE_SQL = ", ".join(f"'{state.value}'" for state in sorted(ACTIVE_STATES))


class Conversation(Base):
    __tablename__ = "conversations"
    __table_args__ = (
        CheckConstraint(
            "satisfaction IS NULL OR satisfaction BETWEEN 1 AND 5",
            name="satisfaction_range",
        ),
        CheckConstraint("fallback_count >= 0", name="fallback_count_positive"),
        # RM4 garanti par la base : au plus une conversation active par client (index partiel).
        Index(
            "ix_conversations_one_active_per_client",
            "client_id",
            unique=True,
            sqlite_where=text(f"state IN ({_ACTIVE_SQL})"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    agent_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), index=True
    )
    state: Mapped[ConversationState] = mapped_column(
        str_enum(ConversationState, "conversation_state"),
        default=ConversationState.NOUVELLE,
        index=True,
    )
    # Incompréhensions consécutives (RM1), remis à zéro dès qu'un message est compris.
    fallback_count: Mapped[int] = mapped_column(default=0)
    # Note de 1 à 5 donnée par le client après résolution (feedback.submitted).
    satisfaction: Mapped[int | None]
    started_at: Mapped[datetime] = mapped_column(TZDateTime(), default=now)
    # Lu toutes les 60 s par le session_watcher (RM3), d'où l'index.
    last_activity_at: Mapped[datetime] = mapped_column(
        TZDateTime(), default=now, index=True
    )
    ended_at: Mapped[datetime | None] = mapped_column(TZDateTime())

    client: Mapped[User] = relationship(foreign_keys=[client_id])
    agent: Mapped[User | None] = relationship(foreign_keys=[agent_id])
    # Composition : messages, escalades et événements disparaissent avec la conversation.
    messages: Mapped[list[Message]] = relationship(
        back_populates="conversation",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="Message.id",
    )
    escalations: Mapped[list[Escalation]] = relationship(
        back_populates="conversation",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="Escalation.id",
    )
    events: Mapped[list[ConversationEvent]] = relationship(
        back_populates="conversation",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="ConversationEvent.id",
    )

    @property
    def is_active(self) -> bool:
        """Vrai tant que l'état n'est ni RESOLUE, ni FERMEE, ni ABANDONNEE (RM4)."""
        return state_is_active(self.state)

    @property
    def preview(self) -> str | None:
        """Première question écrite par le client (historique) ; les clics de boutons (« /… ») sont ignorés."""
        return next(
            (
                message.content[:120]
                for message in self.messages
                if message.sender == "client" and not message.content.startswith("/")
            ),
            None,
        )

    def __repr__(self) -> str:
        return f"<Conversation id={self.id} client={self.client_id} state={self.state}>"

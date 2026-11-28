"""Modèle Escalation : transfert d'une conversation vers un agent humain (RM1, RM2)."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, TZDateTime, now, str_enum
from app.models.user import User

if TYPE_CHECKING:
    from app.models.conversation import Conversation


class EscalationStatus(StrEnum):
    EN_ATTENTE = "en_attente"  # dans la file, aucun agent disponible
    AFFECTEE = "affectee"
    RESOLUE = "resolue"


class EscalationReason(StrEnum):
    """Les trois déclencheurs de RM1."""

    LOW_CONFIDENCE = "low_confidence"  # deux incompréhensions de suite
    REQUEST_HUMAN = "request_human"
    COMPLAIN = "complain"


class Escalation(Base):
    __tablename__ = "escalations"

    id: Mapped[int] = mapped_column(primary_key=True)
    conversation_id: Mapped[int] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE"), index=True
    )
    agent_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), index=True
    )
    reason: Mapped[str] = mapped_column(String(50))  # une valeur de EscalationReason
    # File d'attente des agents : on cherche les escalades EN_ATTENTE par date de création.
    status: Mapped[EscalationStatus] = mapped_column(
        str_enum(EscalationStatus, "escalation_status"),
        default=EscalationStatus.EN_ATTENTE,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(TZDateTime(), default=now)
    assigned_at: Mapped[datetime | None] = mapped_column(TZDateTime())
    resolved_at: Mapped[datetime | None] = mapped_column(TZDateTime())

    conversation: Mapped[Conversation] = relationship(back_populates="escalations")
    agent: Mapped[User | None] = relationship()

    def __repr__(self) -> str:
        return f"<Escalation id={self.id} conversation={self.conversation_id} status={self.status}>"

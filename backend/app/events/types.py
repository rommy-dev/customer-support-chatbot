"""Types des événements applicatifs publiés sur le bus (voir docs/conception/evenements.md)."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any

from app.core.database import now


class EventType(StrEnum):
    """Convention `domaine.action` au passé."""

    SESSION_STARTED = "session.started"
    MESSAGE_RECEIVED = "message.received"
    MESSAGE_SENT = "message.sent"
    NLU_UNDERSTOOD = "nlu.understood"
    NLU_LOW_CONFIDENCE = "nlu.low_confidence"
    ESCALATION_REQUESTED = "escalation.requested"
    CONVERSATION_STATE_CHANGED = "conversation.state_changed"
    CONVERSATION_ESCALATED = "conversation.escalated"
    AGENT_ASSIGNED = "agent.assigned"
    AGENT_AVAILABILITY_CHANGED = "agent.availability_changed"
    CONVERSATION_CLOSED = "conversation.closed"
    FEEDBACK_SUBMITTED = "feedback.submitted"
    SESSION_TIMEOUT = "session.timeout"


class ActorRole(StrEnum):
    """Auteur d'un événement, enregistré dans le journal (RM5)."""

    CLIENT = "client"
    AGENT = "agent"
    ADMIN = "admin"
    SYSTEM = "system"  # bot, machine à états, tâches de fond


# Événements non journalisés : ils ne concernent pas une conversation.
NOT_JOURNALED: frozenset[EventType] = frozenset({EventType.AGENT_AVAILABILITY_CHANGED})


@dataclass(frozen=True, slots=True)
class Event:
    """Fait immuable : « il s'est passé ceci, dans cette conversation, à cause de cet acteur »."""

    type: EventType
    conversation_id: int | None = None
    actor_role: ActorRole = ActorRole.SYSTEM
    actor_id: int | None = None
    data: dict[str, Any] = field(default_factory=dict)
    ts: datetime = field(default_factory=now)

    @property
    def is_journaled(self) -> bool:
        return self.conversation_id is not None and self.type not in NOT_JOURNALED

    def to_dict(self) -> dict[str, Any]:
        """Forme sérialisable, réutilisée par le journal et l'enveloppe WebSocket."""
        return {
            "type": self.type.value,
            "conversation_id": self.conversation_id,
            "actor_role": self.actor_role.value,
            "actor_id": self.actor_id,
            "data": self.data,
            "ts": self.ts.isoformat(),
        }

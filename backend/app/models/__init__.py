"""Importer ici chaque modèle pour qu'il soit enregistré dans Base.metadata (utilisé par Alembic)."""

from app.models.conversation import Conversation
from app.models.conversation_event import ConversationEvent
from app.models.escalation import Escalation, EscalationReason, EscalationStatus
from app.models.message import Message, MessageSender
from app.models.order import Order, OrderStatus
from app.models.user import User, UserRole

__all__ = [
    "Conversation",
    "ConversationEvent",
    "Escalation",
    "EscalationReason",
    "EscalationStatus",
    "Message",
    "MessageSender",
    "Order",
    "OrderStatus",
    "User",
    "UserRole",
]

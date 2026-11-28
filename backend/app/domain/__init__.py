"""Règles métier pures, indépendantes de la base et du bus."""

from app.domain.state_machine import (
    ACTIVE_STATES,
    TERMINAL_STATES,
    ConversationState,
    ConversationStateMachine,
    InvalidTransition,
    Transition,
    state_machine,
)

__all__ = [
    "ACTIVE_STATES",
    "TERMINAL_STATES",
    "ConversationState",
    "ConversationStateMachine",
    "InvalidTransition",
    "Transition",
    "state_machine",
]

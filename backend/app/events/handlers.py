"""Abonnés du bus : journal (RM5), machine à états, affectation des agents (RM2).

Chaque abonné ouvre sa propre session (les événements viennent des routes, du
WebSocket ou des tâches de fond) et **commite avant de publier** un événement de
suite, pour que l'abonné suivant voie ses écritures.

Ordre d'appel garanti par le bus : le journal (abonné à tout) passe en premier, puis
la machine à états, puis l'affectation. La chaîne d'une escalade est donc :

    escalation.requested → [état] EN_ATTENTE_AGENT → conversation.state_changed
                         → conversation.escalated → [affectation] agent.assigned
                         → [état] EN_COURS_AGENT → conversation.state_changed
"""

import logging
from collections.abc import Callable

from sqlalchemy.orm import Session

from app.domain.state_machine import (
    INITIAL_EVENT,
    TERMINAL_STATES,
    TRANSITIONS,
    ConversationState,
    InvalidTransition,
    Transition,
    state_machine,
)
from app.events.bus import EventBus
from app.events.types import Event, EventType
from app.models import (
    Conversation,
    ConversationEvent,
    Escalation,
    EscalationReason,
    EscalationStatus,
)
from app.services import escalation_service

logger = logging.getLogger(__name__)

SessionFactory = Callable[[], Session]

# Événements qui peuvent changer l'état d'une conversation.
STATE_TRIGGERS: frozenset[EventType] = frozenset(
    {INITIAL_EVENT} | {event for row in TRANSITIONS.values() for event in row}
)
ENDED_STATES = TERMINAL_STATES | {ConversationState.RESOLUE}


class JournalHandler:
    """RM5 : une ligne dans `conversation_events` par événement, avec son auteur."""

    def __init__(self, session_factory: SessionFactory) -> None:
        self.session_factory = session_factory

    async def handle(self, event: Event) -> None:
        if not event.is_journaled:
            return
        with self.session_factory() as db:
            conversation = db.get(Conversation, event.conversation_id)
            if conversation is None or self._refused(conversation, event):
                return
            db.add(ConversationEvent.from_event(event))
            db.commit()

    @staticmethod
    def _refused(conversation: Conversation, event: Event) -> bool:
        """RM5 : une transition refusée par la machine à états n'est pas journalisée."""
        if event.type not in STATE_TRIGGERS or event.type is INITIAL_EVENT:
            return False
        if state_machine.can_transition(conversation.state, event.type):
            return False
        logger.warning(
            "Non journalisé (transition refusée) : %s + %s",
            conversation.state.value,
            event.type.value,
        )
        return True


class StateMachineHandler:
    """Applique la table des transitions et publie les conséquences."""

    def __init__(self, bus: EventBus, session_factory: SessionFactory) -> None:
        self.bus = bus
        self.session_factory = session_factory

    async def handle(self, event: Event) -> None:
        if event.conversation_id is None:
            return
        follow_ups: list[Event] = []
        with self.session_factory() as db:
            conversation = db.get(Conversation, event.conversation_id)
            if conversation is None:
                logger.warning("Conversation %s inconnue", event.conversation_id)
                return

            if event.type is INITIAL_EVENT:
                # La conversation est créée directement en NOUVELLE : on journalise
                # seulement la transition « aucun état → NOUVELLE ».
                transition = state_machine.apply(None, event.type)
            else:
                try:
                    transition = state_machine.apply(conversation.state, event.type)
                except InvalidTransition as error:
                    logger.warning(
                        "Événement ignoré par la machine à états : %s", error
                    )
                    return
                if not transition.changed:
                    return
                escalation = self._apply(db, conversation, transition, event)
                if escalation is not None:
                    follow_ups.append(
                        self._event(
                            event,
                            EventType.CONVERSATION_ESCALATED,
                            {
                                "escalation_id": escalation.id,
                                "reason": escalation.reason,
                            },
                        )
                    )
            db.commit()

        state_changed = self._event(
            event, EventType.CONVERSATION_STATE_CHANGED, transition.as_event_data()
        )
        for follow_up in (state_changed, *follow_ups):
            await self.bus.publish(follow_up)

    def _apply(
        self,
        db: Session,
        conversation: Conversation,
        transition: Transition,
        event: Event,
    ) -> Escalation | None:
        """Écrit le nouvel état et ses effets ; renvoie l'escalade créée, s'il y en a une."""
        conversation.state = transition.target
        if transition.resets_fallback_count:
            conversation.fallback_count = 0  # RM1
        if transition.target in ENDED_STATES and conversation.ended_at is None:
            conversation.ended_at = event.ts
        if transition.target is ConversationState.ABANDONNEE:
            # RM3 : une escalade restée sans agent sort de la file d'attente.
            for escalation in conversation.escalations:
                if escalation.status is EscalationStatus.EN_ATTENTE:
                    escalation.status = EscalationStatus.RESOLUE
                    escalation.resolved_at = event.ts

        if not transition.is_escalation:
            return None
        escalation = Escalation(
            conversation_id=conversation.id,
            reason=self._reason(event),
            created_at=event.ts,
        )
        db.add(escalation)
        db.flush()
        return escalation

    @staticmethod
    def _reason(event: Event) -> str:
        if event.type is EventType.NLU_LOW_CONFIDENCE:
            return EscalationReason.LOW_CONFIDENCE.value
        reason = str(event.data.get("reason") or EscalationReason.REQUEST_HUMAN.value)
        known = {reason.value for reason in EscalationReason}
        return reason if reason in known else EscalationReason.REQUEST_HUMAN.value

    @staticmethod
    def _event(cause: Event, event_type: EventType, data: dict) -> Event:
        """Conséquence d'un événement : même conversation, auteur `system`."""
        return Event(type=event_type, conversation_id=cause.conversation_id, data=data)


class AssignmentHandler:
    """RM2 : affecte l'agent disponible le moins chargé, ou laisse l'escalade en file."""

    def __init__(self, session_factory: SessionFactory) -> None:
        self.session_factory = session_factory

    async def handle(self, event: Event) -> None:
        if event.type is EventType.AGENT_AVAILABILITY_CHANGED and not event.data.get(
            "is_available"
        ):
            return
        with self.session_factory() as db:
            assigned = await escalation_service.process_queue(db)
        if assigned:
            logger.info("%d escalade(s) affectée(s) automatiquement", len(assigned))


def register_handlers(bus: EventBus, session_factory: SessionFactory) -> None:
    """Branche les abonnés sur le bus, dans l'ordre voulu (appelé au démarrage)."""
    journal = JournalHandler(session_factory)
    states = StateMachineHandler(bus, session_factory)
    assignment = AssignmentHandler(session_factory)

    bus.subscribe_all(journal.handle)
    for event_type in sorted(STATE_TRIGGERS):
        bus.subscribe(event_type, states.handle)
    bus.subscribe(EventType.CONVERSATION_ESCALATED, assignment.handle)
    bus.subscribe(EventType.AGENT_AVAILABILITY_CHANGED, assignment.handle)

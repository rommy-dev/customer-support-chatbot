"""Rejoue une conversation de démo comme si elle avait traversé le vrai pipeline.

Chaque action (message du client, réponse du bot, prise en charge, clôture…) produit les
mêmes événements que le backend et passe par la **vraie machine à états** : un scénario
impossible lève `InvalidTransition` au lieu de créer des données incohérentes. Le journal
(`conversation_events`), les escalades et l'état final sont donc cohérents entre eux.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from sqlalchemy.orm import Session

from app.core.config import settings
from app.domain.state_machine import TERMINAL_STATES, ConversationState, state_machine
from app.events.types import ActorRole, EventType
from app.models import (
    Conversation,
    ConversationEvent,
    Escalation,
    EscalationReason,
    EscalationStatus,
    Message,
    MessageSender,
    User,
)
from app.services.message_service import ESCALATION_INTENTS, HUMAN_STATES
from app.services.rasa_client import FALLBACK_INTENT

S = ConversationState
E = EventType

# Accueil et boutons identiques à utter_greet (rasa/domain.yml).
GREETING = "Bonjour, je suis l'assistant Tsenako. Sur quel sujet puis-je vous aider ?"
GREETING_BUTTONS = [
    {"title": "Livraison", "payload": '/ask_faq{"faq_topic": "livraison"}'},
    {"title": "Commande", "payload": "/ask_order_status"},
    {"title": "Retour", "payload": '/ask_faq{"faq_topic": "retour"}'},
    {"title": "Paiement", "payload": '/ask_faq{"faq_topic": "paiement"}'},
    {"title": "Compte", "payload": '/ask_faq{"faq_topic": "compte"}'},
    {"title": "Horaires", "payload": '/ask_faq{"faq_topic": "horaires"}'},
]
ESCALATED = (
    "Je vous mets en relation avec un conseiller. Il verra tout notre échange : "
    "vous n'aurez pas à vous répéter."
)


class ConversationReplay:
    def __init__(self, db: Session, client: User, started_at: datetime) -> None:
        self.db = db
        self.client = client
        self.ts = started_at
        self.state: ConversationState | None = None
        self.escalation: Escalation | None = None
        self._pending_reason = EscalationReason.REQUEST_HUMAN

        self.conversation = Conversation(
            client_id=client.id,
            state=S.NOUVELLE,
            started_at=started_at,
            last_activity_at=started_at,
        )
        db.add(self.conversation)
        db.flush()
        self._event(
            E.SESSION_STARTED, ActorRole.CLIENT, client.id, {"client_id": client.id}
        )

    # --- Mécanique ---------------------------------------------------------------

    def wait(self, seconds: float) -> ConversationReplay:
        self.ts += timedelta(seconds=seconds)
        return self

    def _event(
        self,
        event_type: EventType,
        role: ActorRole = ActorRole.SYSTEM,
        actor_id: int | None = None,
        data: dict[str, Any] | None = None,
    ) -> None:
        """Journalise l'événement et applique la transition, comme les abonnés du bus."""
        self._journal(event_type, role, actor_id, data or {})
        transition = state_machine.apply(self.state, event_type)
        if not transition.changed:
            return
        self.state = self.conversation.state = transition.target
        self._journal(E.CONVERSATION_STATE_CHANGED, data=transition.as_event_data())
        if (
            transition.target in TERMINAL_STATES | {S.RESOLUE}
            and not self.conversation.ended_at
        ):
            self.conversation.ended_at = self.ts
        if transition.is_escalation:
            self.escalation = Escalation(
                conversation_id=self.conversation.id,
                reason=self._pending_reason,
                created_at=self.ts,
            )
            self.db.add(self.escalation)
            self.db.flush()
            self._journal(
                E.CONVERSATION_ESCALATED,
                data={
                    "escalation_id": self.escalation.id,
                    "reason": self._pending_reason.value,
                },
            )

    def _journal(
        self,
        event_type: EventType,
        role: ActorRole = ActorRole.SYSTEM,
        actor_id: int | None = None,
        data: dict[str, Any] | None = None,
    ) -> None:
        self.db.add(
            ConversationEvent(
                conversation_id=self.conversation.id,
                type=event_type.value,
                actor_role=role,
                actor_id=actor_id,
                payload=data or {},
                created_at=self.ts,
            )
        )

    def _message(self, sender: MessageSender, text: str, **fields: Any) -> Message:
        message = Message(
            conversation_id=self.conversation.id,
            sender=sender,
            content=text,
            created_at=self.ts,
            **fields,
        )
        self.db.add(message)
        self.db.flush()
        self.conversation.last_activity_at = self.ts
        return message

    def _sent(self, message: Message, role: ActorRole, actor_id: int | None) -> None:
        data = {
            "message_id": message.id,
            "sender": message.sender.value,
            "content": message.content,
        }
        self._event(E.MESSAGE_SENT, role, actor_id, data)

    # --- Actions du scénario -----------------------------------------------------

    def greet(self) -> ConversationReplay:
        """Accueil envoyé par le bot à l'ouverture (« /greet »)."""
        return self.bot(GREETING, buttons=GREETING_BUTTONS)

    def client_says(
        self, text: str, intent: str, confidence: float = 0.92
    ) -> ConversationReplay:
        """Message du client, analysé par Rasa sauf si un humain est attendu ou présent."""
        self.wait(45)
        to_human = self.state in HUMAN_STATES
        message = self._message(
            MessageSender.CLIENT,
            text,
            intent=None if to_human else intent,
            confidence=None if to_human else confidence,
        )
        data = {"message_id": message.id, "content": text}
        self._event(E.MESSAGE_RECEIVED, ActorRole.CLIENT, self.client.id, data)
        if to_human:
            return self

        conversation = self.conversation
        if intent in ESCALATION_INTENTS:
            self._pending_reason = ESCALATION_INTENTS[intent]
            conversation.fallback_count = 0
            self._event(
                E.ESCALATION_REQUESTED, data={"reason": self._pending_reason.value}
            )
        elif intent == FALLBACK_INTENT or confidence < settings.fallback_threshold:
            self._pending_reason = EscalationReason.LOW_CONFIDENCE
            conversation.fallback_count += 1
            data = {
                "intent": intent,
                "confidence": confidence,
                "fallback_count": conversation.fallback_count,
            }
            self._event(E.NLU_LOW_CONFIDENCE, data=data)
        else:
            conversation.fallback_count = 0
            self._event(
                E.NLU_UNDERSTOOD, data={"intent": intent, "confidence": confidence}
            )
        return self

    def bot(
        self, text: str, buttons: list[dict[str, str]] | None = None
    ) -> ConversationReplay:
        self.wait(2)
        self._sent(
            self._message(MessageSender.BOT, text, buttons=buttons),
            ActorRole.SYSTEM,
            None,
        )
        return self

    def escalated(self) -> ConversationReplay:
        return self.bot(ESCALATED)

    def assign(
        self, agent: User, *, mode: str = "auto", after: float = 90
    ) -> ConversationReplay:
        """Prise en charge : automatique (RM2) ou manuelle depuis la file d'attente."""
        assert self.escalation is not None, "aucune escalade à affecter"
        self.wait(after)
        self.escalation.agent_id = agent.id
        self.escalation.status = EscalationStatus.AFFECTEE
        self.escalation.assigned_at = self.ts
        self.conversation.agent_id = agent.id
        manual = mode == "manuel"
        self._event(
            E.AGENT_ASSIGNED,
            ActorRole.AGENT if manual else ActorRole.SYSTEM,
            agent.id if manual else None,
            {"escalation_id": self.escalation.id, "agent_id": agent.id, "mode": mode},
        )
        return self

    def agent_says(self, text: str) -> ConversationReplay:
        agent_id = self.conversation.agent_id
        self.wait(60)
        self._sent(self._message(MessageSender.AGENT, text), ActorRole.AGENT, agent_id)
        return self

    def close(self, by_agent: bool = False) -> ConversationReplay:
        self.wait(20)
        if (
            self.escalation is not None
            and self.escalation.status is not EscalationStatus.RESOLUE
        ):
            self.escalation.status = EscalationStatus.RESOLUE
            self.escalation.resolved_at = self.ts
        if by_agent:
            agent_id = self.conversation.agent_id
            self._event(
                E.CONVERSATION_CLOSED, ActorRole.AGENT, agent_id, {"closed_by": "agent"}
            )
        else:
            self._event(E.CONVERSATION_CLOSED, data={"closed_by": "bot"})
        return self

    def feedback(self, satisfaction: int) -> ConversationReplay:
        self.wait(30)
        self.conversation.satisfaction = satisfaction
        data = {"satisfaction": satisfaction}
        self._event(E.FEEDBACK_SUBMITTED, ActorRole.CLIENT, self.client.id, data)
        return self

    def timeout(self) -> ConversationReplay:
        """RM3 : aucune activité pendant le délai d'inactivité."""
        minutes = settings.session_timeout_minutes
        self.wait(minutes * 60)
        if (
            self.escalation is not None
            and self.escalation.status is EscalationStatus.EN_ATTENTE
        ):
            self.escalation.status = EscalationStatus.RESOLUE  # retirée de la file
            self.escalation.resolved_at = self.ts
        self._event(E.SESSION_TIMEOUT, data={"inactive_minutes": minutes})
        return self

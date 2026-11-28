"""Machine à états d'une conversation (voir docs/conception/etats-conversation.md).

Une transition n'a lieu que si le couple (état courant, événement) figure dans
`TRANSITIONS` ; sinon `InvalidTransition` est levée. Le module est pur : il ne touche
ni à la base ni au bus, ce sont les abonnés (tâche 2.7) qui appliquent les effets.
"""

from dataclasses import dataclass
from enum import StrEnum

from app.events.types import EventType


class ConversationState(StrEnum):
    NOUVELLE = "NOUVELLE"
    EN_COURS_BOT = "EN_COURS_BOT"
    CLARIFICATION = "CLARIFICATION"
    EN_ATTENTE_AGENT = "EN_ATTENTE_AGENT"
    EN_COURS_AGENT = "EN_COURS_AGENT"
    RESOLUE = "RESOLUE"
    FERMEE = "FERMEE"
    ABANDONNEE = "ABANDONNEE"


S = ConversationState
E = EventType

# Conversation active : un client n'en a qu'une à la fois (RM4).
ACTIVE_STATES: frozenset[ConversationState] = frozenset(
    {S.NOUVELLE, S.EN_COURS_BOT, S.CLARIFICATION, S.EN_ATTENTE_AGENT, S.EN_COURS_AGENT}
)
# États de fin : plus aucun échange possible avec le client.
TERMINAL_STATES: frozenset[ConversationState] = frozenset({S.FERMEE, S.ABANDONNEE})

# États où le client peut terminer lui-même : seul l'assistant lui répond. Avec un
# conseiller (en attente ou présent), c'est le conseiller qui clôture.
CLIENT_CLOSABLE_STATES: frozenset[ConversationState] = frozenset(
    {S.EN_COURS_BOT, S.CLARIFICATION}
)

# Le seul événement qui crée une conversation (état « aucun » → NOUVELLE).
INITIAL_EVENT = E.SESSION_STARTED
INITIAL_STATE = S.NOUVELLE

TRANSITIONS: dict[ConversationState, dict[EventType, ConversationState]] = {
    S.NOUVELLE: {
        E.MESSAGE_RECEIVED: S.EN_COURS_BOT,
        E.SESSION_TIMEOUT: S.ABANDONNEE,  # RM3
    },
    S.EN_COURS_BOT: {
        E.NLU_LOW_CONFIDENCE: S.CLARIFICATION,  # RM1, 1er échec
        E.ESCALATION_REQUESTED: S.EN_ATTENTE_AGENT,  # RM1
        E.CONVERSATION_CLOSED: S.RESOLUE,  # « au revoir », ou le client termine
        E.SESSION_TIMEOUT: S.ABANDONNEE,  # RM3
    },
    S.CLARIFICATION: {
        E.NLU_UNDERSTOOD: S.EN_COURS_BOT,  # RM1, compteur remis à zéro
        E.NLU_LOW_CONFIDENCE: S.EN_ATTENTE_AGENT,  # RM1, 2e échec
        E.ESCALATION_REQUESTED: S.EN_ATTENTE_AGENT,  # RM1
        E.CONVERSATION_CLOSED: S.RESOLUE,  # le client termine lui-même
        E.SESSION_TIMEOUT: S.ABANDONNEE,  # RM3
    },
    # Pas de session.timeout : la demande reste en file jusqu'à sa prise en charge (RM2, RM3).
    S.EN_ATTENTE_AGENT: {
        E.AGENT_ASSIGNED: S.EN_COURS_AGENT,  # RM2
    },
    S.EN_COURS_AGENT: {
        E.CONVERSATION_CLOSED: S.RESOLUE,  # clôture par l'agent
    },
    S.RESOLUE: {
        E.FEEDBACK_SUBMITTED: S.FERMEE,
        E.SESSION_TIMEOUT: S.FERMEE,  # fermée sans évaluation
    },
    S.FERMEE: {},
    S.ABANDONNEE: {},
}

# Acceptés dans tout état actif sans changer l'état (journalisés, pas de state_changed).
# Une entrée de TRANSITIONS est prioritaire (ex. message.received en NOUVELLE).
NEUTRAL_EVENTS: frozenset[EventType] = frozenset(
    {E.MESSAGE_RECEIVED, E.MESSAGE_SENT, E.NLU_UNDERSTOOD}
)


class InvalidTransition(Exception):
    """Le couple (état, événement) n'est pas prévu par la table des transitions."""

    def __init__(self, state: ConversationState | None, event_type: EventType) -> None:
        self.state = state
        self.event_type = event_type
        source = state.value if state is not None else "aucun état"
        super().__init__(f"Transition interdite : {source} + {event_type.value}")


@dataclass(frozen=True, slots=True)
class Transition:
    """Résultat d'un événement appliqué à un état, avec les effets à déclencher."""

    source: ConversationState | None
    target: ConversationState
    trigger: EventType

    @property
    def changed(self) -> bool:
        """Faux pour un événement neutre : ne publie pas `conversation.state_changed`."""
        return self.source != self.target

    @property
    def is_escalation(self) -> bool:
        """Entrée dans EN_ATTENTE_AGENT : créer une Escalation et publier `conversation.escalated`."""
        return self.changed and self.target is S.EN_ATTENTE_AGENT

    @property
    def resets_fallback_count(self) -> bool:
        """Retour en EN_COURS_BOT depuis CLARIFICATION : `fallback_count` repart à zéro (RM1)."""
        return self.source is S.CLARIFICATION and self.target is S.EN_COURS_BOT

    def as_event_data(self) -> dict[str, str | None]:
        """Contenu `data` de l'événement `conversation.state_changed`."""
        return {
            "from": self.source.value if self.source is not None else None,
            "to": self.target.value,
            "trigger": self.trigger.value,
        }


class ConversationStateMachine:
    """Applique la table des transitions ; sans état propre, une seule instance suffit."""

    def __init__(
        self,
        transitions: dict[
            ConversationState, dict[EventType, ConversationState]
        ] = TRANSITIONS,
    ) -> None:
        self.transitions = transitions

    def next_state(
        self, state: ConversationState | None, event_type: EventType
    ) -> ConversationState:
        """État d'arrivée, ou `InvalidTransition` si l'événement est interdit dans cet état."""
        if state is None:
            if event_type is INITIAL_EVENT:
                return INITIAL_STATE
            raise InvalidTransition(state, event_type)

        target = self.transitions.get(state, {}).get(event_type)
        if target is not None:
            return target
        if state in ACTIVE_STATES and event_type in NEUTRAL_EVENTS:
            return state
        raise InvalidTransition(state, event_type)

    def can_transition(
        self, state: ConversationState | None, event_type: EventType
    ) -> bool:
        try:
            self.next_state(state, event_type)
        except InvalidTransition:
            return False
        return True

    def apply(
        self, state: ConversationState | None, event_type: EventType
    ) -> Transition:
        """Comme `next_state`, mais renvoie la transition complète pour l'abonné du bus."""
        target = self.next_state(state, event_type)
        return Transition(source=state, target=target, trigger=event_type)

    def allowed_events(self, state: ConversationState) -> frozenset[EventType]:
        """Événements acceptés dans un état (utile pour les messages d'erreur et les tests)."""
        allowed = set(self.transitions.get(state, {}))
        if state in ACTIVE_STATES:
            allowed |= NEUTRAL_EVENTS
        return frozenset(allowed)


def is_active(state: ConversationState) -> bool:
    return state in ACTIVE_STATES


state_machine = ConversationStateMachine()

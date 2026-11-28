"""Tests unitaires de la machine à états : table des transitions, événements neutres, effets, scénarios."""

import pytest

from app.domain.state_machine import (
    ACTIVE_STATES,
    CLIENT_CLOSABLE_STATES,
    TERMINAL_STATES,
    TRANSITIONS,
    ConversationState,
    InvalidTransition,
    is_active,
    state_machine,
)
from app.events.types import EventType

S = ConversationState
E = EventType

# Table du document de conception, recopiée à la main : le code doit la respecter exactement.
EXPECTED_TRANSITIONS = [
    (None, E.SESSION_STARTED, S.NOUVELLE),
    (S.NOUVELLE, E.MESSAGE_RECEIVED, S.EN_COURS_BOT),
    (S.EN_COURS_BOT, E.NLU_LOW_CONFIDENCE, S.CLARIFICATION),
    (S.EN_COURS_BOT, E.ESCALATION_REQUESTED, S.EN_ATTENTE_AGENT),
    (S.EN_COURS_BOT, E.CONVERSATION_CLOSED, S.RESOLUE),
    (S.EN_COURS_BOT, E.SESSION_TIMEOUT, S.ABANDONNEE),
    (S.CLARIFICATION, E.NLU_UNDERSTOOD, S.EN_COURS_BOT),
    (S.CLARIFICATION, E.NLU_LOW_CONFIDENCE, S.EN_ATTENTE_AGENT),
    (S.CLARIFICATION, E.ESCALATION_REQUESTED, S.EN_ATTENTE_AGENT),
    (S.CLARIFICATION, E.CONVERSATION_CLOSED, S.RESOLUE),
    (S.CLARIFICATION, E.SESSION_TIMEOUT, S.ABANDONNEE),
    (S.NOUVELLE, E.SESSION_TIMEOUT, S.ABANDONNEE),
    (S.EN_ATTENTE_AGENT, E.AGENT_ASSIGNED, S.EN_COURS_AGENT),
    (S.EN_ATTENTE_AGENT, E.SESSION_TIMEOUT, S.ABANDONNEE),
    (S.EN_COURS_AGENT, E.CONVERSATION_CLOSED, S.RESOLUE),
    (S.RESOLUE, E.FEEDBACK_SUBMITTED, S.FERMEE),
    (S.RESOLUE, E.SESSION_TIMEOUT, S.FERMEE),
]

NEUTRAL = [E.MESSAGE_RECEIVED, E.MESSAGE_SENT, E.NLU_UNDERSTOOD]


# --- Table des transitions -------------------------------------------------------


@pytest.mark.parametrize(("source", "event", "target"), EXPECTED_TRANSITIONS)
def test_documented_transitions(source, event, target) -> None:
    assert state_machine.next_state(source, event) is target
    assert state_machine.can_transition(source, event)


def test_table_has_no_undocumented_transition() -> None:
    coded = {
        (source, event, target)
        for source, row in TRANSITIONS.items()
        for event, target in row.items()
    }
    documented = {t for t in EXPECTED_TRANSITIONS if t[0] is not None}
    assert coded == documented


def test_every_state_has_a_row() -> None:
    assert set(TRANSITIONS) == set(ConversationState)


def test_active_and_terminal_states() -> None:
    assert ACTIVE_STATES == {
        S.NOUVELLE,
        S.EN_COURS_BOT,
        S.CLARIFICATION,
        S.EN_ATTENTE_AGENT,
        S.EN_COURS_AGENT,
    }
    assert TERMINAL_STATES == {S.FERMEE, S.ABANDONNEE}
    assert is_active(S.EN_COURS_AGENT)
    assert not is_active(S.RESOLUE)


# --- Événements neutres ----------------------------------------------------------


@pytest.mark.parametrize("state", sorted(ACTIVE_STATES - {S.NOUVELLE, S.CLARIFICATION}))
@pytest.mark.parametrize("event", NEUTRAL)
def test_neutral_events_keep_the_state(state, event) -> None:
    transition = state_machine.apply(state, event)

    assert transition.target is state
    assert not transition.changed


def test_transition_takes_priority_over_neutral_event() -> None:
    assert state_machine.next_state(S.NOUVELLE, E.MESSAGE_RECEIVED) is S.EN_COURS_BOT
    assert state_machine.next_state(S.CLARIFICATION, E.NLU_UNDERSTOOD) is S.EN_COURS_BOT
    # mais les autres neutres restent neutres dans ces états
    assert state_machine.next_state(S.NOUVELLE, E.MESSAGE_SENT) is S.NOUVELLE
    assert (
        state_machine.next_state(S.CLARIFICATION, E.MESSAGE_RECEIVED) is S.CLARIFICATION
    )


@pytest.mark.parametrize("state", [S.RESOLUE, S.FERMEE, S.ABANDONNEE])
@pytest.mark.parametrize("event", NEUTRAL)
def test_neutral_events_are_refused_once_the_conversation_is_over(state, event) -> None:
    with pytest.raises(InvalidTransition):
        state_machine.next_state(state, event)


# --- Transitions interdites ------------------------------------------------------


@pytest.mark.parametrize(
    ("state", "event"),
    [
        (None, E.MESSAGE_RECEIVED),  # pas de message sans conversation ouverte
        (S.NOUVELLE, E.SESSION_STARTED),  # RM4 : pas de seconde ouverture
        (S.NOUVELLE, E.AGENT_ASSIGNED),
        (S.EN_COURS_BOT, E.AGENT_ASSIGNED),  # pas d'agent sans escalade
        (S.EN_ATTENTE_AGENT, E.CONVERSATION_CLOSED),
        (S.EN_ATTENTE_AGENT, E.ESCALATION_REQUESTED),  # déjà escaladée
        (S.EN_COURS_AGENT, E.NLU_LOW_CONFIDENCE),  # le bot ne répond plus
        (S.EN_COURS_AGENT, E.SESSION_TIMEOUT),  # un agent est présent
        (S.EN_COURS_BOT, E.FEEDBACK_SUBMITTED),  # évaluation seulement après résolution
        (S.FERMEE, E.SESSION_TIMEOUT),
        (S.ABANDONNEE, E.MESSAGE_RECEIVED),
    ],
)
def test_invalid_transitions_raise(state, event) -> None:
    assert not state_machine.can_transition(state, event)
    with pytest.raises(InvalidTransition) as error:
        state_machine.next_state(state, event)

    assert error.value.state is state
    assert error.value.event_type is event


def test_invalid_transition_message_is_readable() -> None:
    with pytest.raises(InvalidTransition, match="FERMEE \\+ message.received"):
        state_machine.next_state(S.FERMEE, E.MESSAGE_RECEIVED)
    with pytest.raises(InvalidTransition, match="aucun état \\+ message.sent"):
        state_machine.next_state(None, E.MESSAGE_SENT)


@pytest.mark.parametrize("state", list(TERMINAL_STATES))
def test_terminal_states_accept_nothing(state) -> None:
    assert state_machine.allowed_events(state) == frozenset()


def test_allowed_events_of_an_active_state_include_neutral_ones() -> None:
    assert state_machine.allowed_events(S.EN_ATTENTE_AGENT) == {
        E.AGENT_ASSIGNED,
        E.SESSION_TIMEOUT,
        *NEUTRAL,
    }


# --- Effets de bord signalés par la transition -----------------------------------


@pytest.mark.parametrize("source", [S.EN_COURS_BOT, S.CLARIFICATION])
def test_escalation_request_enters_waiting_state(source) -> None:
    assert state_machine.apply(source, E.ESCALATION_REQUESTED).is_escalation


def test_second_low_confidence_is_an_escalation() -> None:
    assert not state_machine.apply(S.EN_COURS_BOT, E.NLU_LOW_CONFIDENCE).is_escalation
    assert state_machine.apply(S.CLARIFICATION, E.NLU_LOW_CONFIDENCE).is_escalation


def test_staying_in_waiting_state_is_not_a_new_escalation() -> None:
    assert not state_machine.apply(S.EN_ATTENTE_AGENT, E.MESSAGE_RECEIVED).is_escalation


def test_understood_after_clarification_resets_fallback_count() -> None:
    assert state_machine.apply(S.CLARIFICATION, E.NLU_UNDERSTOOD).resets_fallback_count
    assert not state_machine.apply(
        S.EN_COURS_BOT, E.NLU_UNDERSTOOD
    ).resets_fallback_count


def test_transition_event_data() -> None:
    transition = state_machine.apply(S.EN_COURS_BOT, E.NLU_LOW_CONFIDENCE)
    assert transition.as_event_data() == {
        "from": "EN_COURS_BOT",
        "to": "CLARIFICATION",
        "trigger": "nlu.low_confidence",
    }
    assert state_machine.apply(None, E.SESSION_STARTED).as_event_data()["from"] is None


# --- Scénarios complets ----------------------------------------------------------


def run(events: list[EventType]) -> list[ConversationState]:
    state = None
    states = []
    for event in events:
        state = state_machine.next_state(state, event)
        states.append(state)
    return states


def test_scenario_escalation_after_two_misunderstandings() -> None:
    """Chaîne du catalogue des événements, jusqu'à l'évaluation du client."""
    states = run(
        [
            E.SESSION_STARTED,
            E.MESSAGE_RECEIVED,
            E.NLU_LOW_CONFIDENCE,
            E.MESSAGE_RECEIVED,
            E.NLU_LOW_CONFIDENCE,
            E.AGENT_ASSIGNED,
            E.MESSAGE_SENT,
            E.CONVERSATION_CLOSED,
            E.FEEDBACK_SUBMITTED,
        ]
    )
    assert states == [
        S.NOUVELLE,
        S.EN_COURS_BOT,
        S.CLARIFICATION,
        S.CLARIFICATION,
        S.EN_ATTENTE_AGENT,
        S.EN_COURS_AGENT,
        S.EN_COURS_AGENT,
        S.RESOLUE,
        S.FERMEE,
    ]


def test_scenario_bot_resolves_then_client_leaves() -> None:
    states = run(
        [
            E.SESSION_STARTED,
            E.MESSAGE_RECEIVED,
            E.NLU_UNDERSTOOD,
            E.MESSAGE_SENT,
            E.CONVERSATION_CLOSED,
            E.SESSION_TIMEOUT,
        ]
    )
    assert states[-3:] == [S.EN_COURS_BOT, S.RESOLUE, S.FERMEE]


def test_scenario_client_abandons_while_waiting_for_an_agent() -> None:
    states = run(
        [
            E.SESSION_STARTED,
            E.MESSAGE_RECEIVED,
            E.ESCALATION_REQUESTED,
            E.SESSION_TIMEOUT,
        ]
    )
    assert states[-1] is S.ABANDONNEE


def test_client_can_close_only_while_the_bot_answers() -> None:
    """Le client termine seul avec l'assistant ; avec un conseiller, c'est lui qui clôture."""
    assert CLIENT_CLOSABLE_STATES == {S.EN_COURS_BOT, S.CLARIFICATION}
    for state in CLIENT_CLOSABLE_STATES:
        assert state_machine.next_state(state, E.CONVERSATION_CLOSED) is S.RESOLUE

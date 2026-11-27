"""Tests du pipeline d'un message client : Rasa, événements NLU (RM1), réponses du bot, clôture."""

from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.domain.state_machine import ConversationState
from app.events import Event, EventType
from app.models import Conversation, Message, MessageSender, User, UserRole
from app.services.message_service import RASA_DOWN_MESSAGE
from tests.conftest import FakeRasa, auth_headers

S = ConversationState
E = EventType


@pytest.fixture
def client_user(make_user: Callable[..., User]) -> User:
    return make_user(UserRole.CLIENT)


@pytest.fixture
def conversation(db: Session, client_user: User) -> Conversation:
    conversation = Conversation(client_id=client_user.id, state=S.EN_COURS_BOT)
    db.add(conversation)
    db.commit()
    return conversation


def send(client: TestClient, conversation: Conversation, user: User, text: str):
    return client.post(
        f"/api/conversations/{conversation.id}/messages",
        json={"content": text},
        headers=auth_headers(user),
    )


def types(events: list[Event]) -> list[EventType]:
    return [event.type for event in events]


# --- Message compris -------------------------------------------------------------


def test_understood_message_gets_the_bot_answer(
    client: TestClient,
    db: Session,
    client_user: User,
    conversation: Conversation,
    fake_rasa: FakeRasa,
    bus_events: list[Event],
) -> None:
    fake_rasa.reply(
        "Comptez 2 à 3 jours à Antananarivo.", intent="ask_faq", confidence=0.87
    )

    response = send(client, conversation, client_user, "Quels sont les délais ?")

    assert response.status_code == 201
    client_msg, bot_msg = response.json()
    assert (client_msg["sender"], client_msg["intent"], client_msg["confidence"]) == (
        "client",
        "ask_faq",
        0.87,
    )
    assert (bot_msg["sender"], bot_msg["content"]) == (
        "bot",
        "Comptez 2 à 3 jours à Antananarivo.",
    )
    assert fake_rasa.calls == [
        (f"conversation-{conversation.id}", "Quels sont les délais ?")
    ]
    assert types(bus_events) == [E.MESSAGE_RECEIVED, E.NLU_UNDERSTOOD, E.MESSAGE_SENT]
    assert bus_events[1].data == {"intent": "ask_faq", "confidence": 0.87}
    assert bus_events[2].data["sender"] == "bot"

    stored = db.get(Message, client_msg["id"])
    assert (stored.intent, stored.confidence) == ("ask_faq", 0.87)


def test_understood_message_resets_the_fallback_count(
    client: TestClient,
    db: Session,
    client_user: User,
    conversation: Conversation,
    fake_rasa: FakeRasa,
) -> None:
    conversation.state = S.CLARIFICATION
    conversation.fallback_count = 1
    db.commit()
    fake_rasa.reply("Voici la réponse.")

    send(client, conversation, client_user, "Je reformule : délais de livraison ?")

    db.refresh(conversation)
    assert conversation.fallback_count == 0


def test_bot_buttons_are_saved_and_returned(
    client: TestClient,
    db: Session,
    client_user: User,
    conversation: Conversation,
    fake_rasa,
) -> None:
    fake_rasa.reply(
        "Quel thème vous intéresse ?",
        intent="greet",
        buttons=[
            ("Livraison", '/ask_faq{"faq_topic": "livraison"}'),
            ("Commande", "/ask_order_status"),
        ],
    )

    _, bot_msg = send(client, conversation, client_user, "Bonjour").json()

    assert bot_msg["buttons"] == [
        {"title": "Livraison", "payload": '/ask_faq{"faq_topic": "livraison"}'},
        {"title": "Commande", "payload": "/ask_order_status"},
    ]
    assert db.get(Message, bot_msg["id"]).buttons == bot_msg["buttons"]


# --- RM1 : incompréhension et escalade -------------------------------------------


def test_low_confidence_is_published_with_the_fallback_count(
    client: TestClient,
    db: Session,
    client_user: User,
    conversation: Conversation,
    fake_rasa: FakeRasa,
    bus_events: list[Event],
) -> None:
    fake_rasa.reply("Pouvez-vous reformuler ?", intent="nlu_fallback", confidence=0.21)

    send(client, conversation, client_user, "azerty")

    assert types(bus_events) == [
        E.MESSAGE_RECEIVED,
        E.NLU_LOW_CONFIDENCE,
        E.MESSAGE_SENT,
    ]
    assert bus_events[1].data == {
        "intent": "nlu_fallback",
        "confidence": 0.21,
        "fallback_count": 1,
    }
    db.refresh(conversation)
    assert conversation.fallback_count == 1


@pytest.mark.parametrize(
    ("intent", "escalation_reason", "expected"),
    [
        ("request_human", "request_human", "request_human"),
        ("complain", "complain", "complain"),
        ("inform", "complain", "complain"),  # seule l'action Rasa a signalé l'escalade
    ],
)
def test_escalation_request_is_published(
    client: TestClient,
    client_user: User,
    conversation: Conversation,
    fake_rasa: FakeRasa,
    bus_events: list[Event],
    intent: str,
    escalation_reason: str,
    expected: str,
) -> None:
    fake_rasa.reply(
        "Je vous mets en relation avec un conseiller.",
        intent=intent,
        escalation_reason=escalation_reason,
    )

    send(client, conversation, client_user, "Je veux un humain")

    assert types(bus_events) == [
        E.MESSAGE_RECEIVED,
        E.ESCALATION_REQUESTED,
        E.MESSAGE_SENT,
    ]
    assert bus_events[1].data == {"reason": expected}


@pytest.mark.parametrize("state", [S.EN_ATTENTE_AGENT, S.EN_COURS_AGENT])
def test_rasa_is_skipped_when_a_human_is_expected(
    client: TestClient,
    db: Session,
    client_user: User,
    conversation: Conversation,
    fake_rasa: FakeRasa,
    bus_events: list[Event],
    state: ConversationState,
) -> None:
    conversation.state = state
    db.commit()

    response = send(client, conversation, client_user, "Toujours là ?")

    assert len(response.json()) == 1
    assert fake_rasa.calls == []
    assert types(bus_events) == [E.MESSAGE_RECEIVED]


# --- Rasa indisponible -----------------------------------------------------------


def test_rasa_down_gives_a_system_message(
    client: TestClient,
    client_user: User,
    conversation: Conversation,
    fake_rasa: FakeRasa,
    bus_events: list[Event],
) -> None:
    fake_rasa.down = True

    response = send(client, conversation, client_user, "Bonjour")

    assert response.status_code == 201
    client_msg, system_msg = response.json()
    assert client_msg["intent"] is None
    assert (system_msg["sender"], system_msg["content"]) == (
        "system",
        RASA_DOWN_MESSAGE,
    )
    assert types(bus_events) == [E.MESSAGE_RECEIVED, E.MESSAGE_SENT]


# --- Au revoir -------------------------------------------------------------------


def test_goodbye_closes_the_conversation(
    client: TestClient,
    client_user: User,
    conversation: Conversation,
    fake_rasa: FakeRasa,
    bus_events: list[Event],
) -> None:
    fake_rasa.reply("Au revoir et merci de votre visite !", intent="goodbye")

    send(client, conversation, client_user, "Au revoir")

    assert types(bus_events) == [
        E.MESSAGE_RECEIVED,
        E.NLU_UNDERSTOOD,
        E.MESSAGE_SENT,
        E.CONVERSATION_CLOSED,
    ]
    closed = bus_events[-1]
    assert closed.data == {"closed_by": "bot"}
    assert closed.actor_id is None


def test_goodbye_during_clarification_also_closes(
    client: TestClient,
    db: Session,
    client_user: User,
    conversation: Conversation,
    fake_rasa: FakeRasa,
    bus_events: list[Event],
) -> None:
    """« Au revoir » ferme aussi la conversation pendant une demande de reformulation."""
    conversation.state = S.CLARIFICATION
    db.commit()
    fake_rasa.reply("Au revoir !", intent="goodbye")

    send(client, conversation, client_user, "Au revoir")

    assert types(bus_events)[-1] is E.CONVERSATION_CLOSED


# --- Accueil à l'ouverture -------------------------------------------------------


def test_opening_sends_the_greeting(
    client: TestClient, client_user: User, fake_rasa: FakeRasa, bus_events: list[Event]
) -> None:
    fake_rasa.reply(
        "Bonjour ! Je suis l'assistant Tsenako.",
        intent="greet",
        buttons=[("Livraison", '/ask_faq{"faq_topic": "livraison"}')],
    )

    body = client.post("/api/conversations", headers=auth_headers(client_user)).json()

    assert fake_rasa.calls == [(f"conversation-{body['id']}", "/greet")]
    [greeting] = body["messages"]
    assert greeting["sender"] == "bot"
    assert greeting["buttons"][0]["title"] == "Livraison"
    assert types(bus_events) == [E.SESSION_STARTED, E.MESSAGE_SENT]


def test_opening_works_when_rasa_is_down(
    client: TestClient, client_user: User, fake_rasa: FakeRasa
) -> None:
    fake_rasa.down = True

    response = client.post("/api/conversations", headers=auth_headers(client_user))

    assert response.status_code == 201
    assert response.json()["messages"] == []


def test_resuming_does_not_greet_again(
    client: TestClient,
    client_user: User,
    conversation: Conversation,
    fake_rasa: FakeRasa,
) -> None:
    client.post("/api/conversations", headers=auth_headers(client_user))
    assert fake_rasa.calls == []


# --- Avec les vrais abonnés du bus (tâche 2.7) --------------------------------


@pytest.mark.usefixtures("live_bus")
def test_two_misunderstandings_lead_to_an_agent_and_silence_the_bot(
    client: TestClient,
    db: Session,
    client_user: User,
    fake_rasa: FakeRasa,
) -> None:
    conversation = Conversation(client_id=client_user.id)  # NOUVELLE
    db.add(conversation)
    db.commit()
    fake_rasa.reply("Pouvez-vous reformuler ?", intent="nlu_fallback", confidence=0.2)
    fake_rasa.reply(
        "Je vous mets en relation avec un conseiller.",
        intent="nlu_fallback",
        confidence=0.1,
        escalation_reason="low_confidence",
    )

    send(client, conversation, client_user, "hmm")
    db.refresh(conversation)
    assert conversation.state is S.CLARIFICATION

    send(client, conversation, client_user, "azerty")
    db.refresh(conversation)
    assert conversation.state is S.EN_ATTENTE_AGENT
    assert conversation.fallback_count == 2

    send(client, conversation, client_user, "Il y a quelqu'un ?")
    assert len(fake_rasa.calls) == 2  # le 3e message va à l'agent, pas au bot
    senders = [m.sender for m in conversation.messages]
    assert senders.count(MessageSender.CLIENT) == 3


# --- Bouton « Parler à un conseiller » -------------------------------------------


@pytest.mark.parametrize("rasa_down", [False, True])
def test_request_human_button_escalates_without_rasa(
    client: TestClient,
    db: Session,
    client_user: User,
    conversation: Conversation,
    fake_rasa: FakeRasa,
    bus_events: list[Event],
    rasa_down: bool,
) -> None:
    """Recours quand l'assistant est indisponible : l'escalade ne dépend pas de Rasa."""
    fake_rasa.down = rasa_down

    client_msg, bot_msg = send(
        client, conversation, client_user, "/request_human"
    ).json()

    assert fake_rasa.calls == []
    assert types(bus_events) == [
        E.MESSAGE_RECEIVED,
        E.ESCALATION_REQUESTED,
        E.MESSAGE_SENT,
    ]
    assert bus_events[1].data == {"reason": "request_human"}
    assert (client_msg["intent"], client_msg["confidence"]) == ("request_human", 1.0)
    assert bot_msg["sender"] == "bot"
    assert bot_msg["content"].startswith("Je vous mets en relation avec un conseiller")

"""Tests de l'API des conversations : RM4, droits par rôle, messages, clôture, évaluation, événements."""

from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.domain.state_machine import ConversationState
from app.events import ActorRole, Event, EventType
from app.models import (
    Conversation,
    Escalation,
    EscalationReason,
    EscalationStatus,
    Message,
    MessageSender,
    User,
    UserRole,
)
from tests.conftest import auth_headers

S = ConversationState


@pytest.fixture
def client_user(make_user: Callable[..., User]) -> User:
    return make_user(UserRole.CLIENT)


@pytest.fixture
def agent_user(make_user: Callable[..., User]) -> User:
    return make_user(UserRole.AGENT, is_available=True)


@pytest.fixture
def admin_user(make_user: Callable[..., User]) -> User:
    return make_user(UserRole.ADMIN)


@pytest.fixture
def make_conversation(db: Session) -> Callable[..., Conversation]:
    def _make(
        client: User, state: ConversationState = S.EN_COURS_BOT, **fields
    ) -> Conversation:
        conversation = Conversation(client_id=client.id, state=state, **fields)
        db.add(conversation)
        db.commit()
        return conversation

    return _make


def types(events: list[Event]) -> list[EventType]:
    return [event.type for event in events]


# --- Ouverture et reprise (RM4) --------------------------------------------------


def test_client_opens_a_conversation(
    client: TestClient, client_user: User, bus_events: list[Event]
) -> None:
    response = client.post("/api/conversations", headers=auth_headers(client_user))

    assert response.status_code == 201
    body = response.json()
    assert body["state"] == "NOUVELLE"
    assert body["is_active"] is True
    assert body["client"] == {
        "id": client_user.id,
        "name": client_user.name,
        "role": "client",
    }
    assert body["agent"] is None
    assert body["messages"] == []

    [event] = bus_events
    assert event.type is EventType.SESSION_STARTED
    assert event.conversation_id == body["id"]
    assert event.actor_role is ActorRole.CLIENT
    assert event.actor_id == client_user.id


def test_rm4_second_opening_resumes_the_active_conversation(
    client: TestClient, client_user: User, bus_events: list[Event]
) -> None:
    first = client.post("/api/conversations", headers=auth_headers(client_user)).json()
    second = client.post("/api/conversations", headers=auth_headers(client_user))

    assert second.status_code == 200
    assert second.json()["id"] == first["id"]
    assert types(bus_events) == [EventType.SESSION_STARTED]  # pas de 2e session.started


def test_rm4_new_conversation_after_the_previous_one_ended(
    client: TestClient, client_user: User, make_conversation
) -> None:
    old = make_conversation(client_user, S.FERMEE)

    response = client.post("/api/conversations", headers=auth_headers(client_user))

    assert response.status_code == 201
    assert response.json()["id"] != old.id


def test_resumed_conversation_contains_its_history(
    client: TestClient, db: Session, client_user: User, make_conversation
) -> None:
    conversation = make_conversation(client_user)
    db.add_all(
        [
            Message(
                conversation_id=conversation.id,
                sender=MessageSender.CLIENT,
                content="Bonjour",
            ),
            Message(
                conversation_id=conversation.id,
                sender=MessageSender.BOT,
                content="Salut !",
            ),
        ]
    )
    db.commit()

    body = client.post("/api/conversations", headers=auth_headers(client_user)).json()

    assert [m["content"] for m in body["messages"]] == ["Bonjour", "Salut !"]


def test_get_active_conversation(
    client: TestClient, client_user: User, make_conversation
) -> None:
    headers = auth_headers(client_user)
    assert client.get("/api/conversations/active", headers=headers).json() is None

    conversation = make_conversation(client_user)
    assert (
        client.get("/api/conversations/active", headers=headers).json()["id"]
        == conversation.id
    )


@pytest.mark.parametrize("role", [UserRole.AGENT, UserRole.ADMIN])
def test_only_clients_open_conversations(
    client: TestClient, make_user: Callable[..., User], role: UserRole
) -> None:
    response = client.post("/api/conversations", headers=auth_headers(make_user(role)))
    assert response.status_code == 403


def test_conversations_require_authentication(client: TestClient) -> None:
    assert client.get("/api/conversations").status_code == 401


# --- Liste et droits d'accès -----------------------------------------------------


def test_list_is_filtered_by_role(
    client: TestClient,
    make_user: Callable[..., User],
    agent_user: User,
    admin_user: User,
    make_conversation,
) -> None:
    alice, bob = make_user(), make_user()
    mine = make_conversation(alice, S.EN_COURS_AGENT, agent_id=agent_user.id)
    other = make_conversation(bob)

    def ids(user: User, query: str = "") -> set[int]:
        response = client.get(f"/api/conversations{query}", headers=auth_headers(user))
        return {c["id"] for c in response.json()}

    assert ids(alice) == {mine.id}
    assert ids(bob) == {other.id}
    assert ids(agent_user) == {mine.id}
    assert ids(admin_user) == {mine.id, other.id}
    assert ids(admin_user, f"?client_id={bob.id}") == {other.id}
    assert ids(admin_user, "?state=EN_COURS_AGENT") == {mine.id}
    assert ids(alice, f"?client_id={bob.id}") == {
        mine.id
    }  # filtre ignoré pour un client


def test_client_cannot_read_someone_else_conversation(
    client: TestClient, make_user: Callable[..., User], make_conversation
) -> None:
    owner, intruder = make_user(), make_user()
    conversation = make_conversation(owner)

    response = client.get(
        f"/api/conversations/{conversation.id}", headers=auth_headers(intruder)
    )

    assert response.status_code == 403


def test_agent_sees_waiting_conversation_but_not_unrelated_ones(
    client: TestClient,
    db: Session,
    client_user: User,
    agent_user: User,
    make_user,
    make_conversation,
) -> None:
    waiting = make_conversation(client_user, S.EN_ATTENTE_AGENT)
    db.add(
        Escalation(conversation_id=waiting.id, reason=EscalationReason.REQUEST_HUMAN)
    )
    db.commit()
    unrelated = make_conversation(make_user())
    headers = auth_headers(agent_user)

    assert (
        client.get(f"/api/conversations/{waiting.id}", headers=headers).status_code
        == 200
    )
    assert (
        client.get(f"/api/conversations/{unrelated.id}", headers=headers).status_code
        == 403
    )


def test_unknown_conversation_is_404(client: TestClient, admin_user: User) -> None:
    response = client.get("/api/conversations/999", headers=auth_headers(admin_user))
    assert response.status_code == 404
    assert response.json() == {"detail": "Conversation introuvable"}


# --- Messages --------------------------------------------------------------------


def test_client_message_is_saved_and_published(
    client: TestClient, client_user: User, make_conversation, bus_events: list[Event]
) -> None:
    conversation = make_conversation(client_user, S.NOUVELLE)

    response = client.post(
        f"/api/conversations/{conversation.id}/messages",
        json={"content": "  Où est ma commande ?  "},
        headers=auth_headers(client_user),
    )

    assert response.status_code == 201
    [message] = response.json()
    assert message["sender"] == "client"
    assert message["content"] == "Où est ma commande ?"

    # le faux Rasa comprend le message par défaut (sans réponse du bot)
    assert types(bus_events) == [EventType.MESSAGE_RECEIVED, EventType.NLU_UNDERSTOOD]
    event = bus_events[0]
    assert event.data == {
        "message_id": message["id"],
        "content": "Où est ma commande ?",
    }

    history = client.get(
        f"/api/conversations/{conversation.id}/messages",
        headers=auth_headers(client_user),
    ).json()
    assert [m["id"] for m in history] == [message["id"]]


@pytest.mark.parametrize("content", ["", "   ", "x" * 2001])
def test_message_content_is_validated(
    client: TestClient, client_user: User, make_conversation, content: str
) -> None:
    conversation = make_conversation(client_user)
    response = client.post(
        f"/api/conversations/{conversation.id}/messages",
        json={"content": content},
        headers=auth_headers(client_user),
    )
    assert response.status_code == 422


@pytest.mark.parametrize("state", [S.RESOLUE, S.FERMEE, S.ABANDONNEE])
def test_client_cannot_write_in_an_ended_conversation(
    client: TestClient,
    client_user: User,
    make_conversation,
    state: ConversationState,
    bus_events: list[Event],
) -> None:
    conversation = make_conversation(client_user, state)

    response = client.post(
        f"/api/conversations/{conversation.id}/messages",
        json={"content": "Encore une question"},
        headers=auth_headers(client_user),
    )

    assert response.status_code == 409
    assert response.json()["state"] == state.value
    assert response.json()["event"] == "message.received"
    assert bus_events == []


def test_assigned_agent_replies(
    client: TestClient,
    client_user: User,
    agent_user: User,
    make_conversation,
    bus_events: list[Event],
) -> None:
    conversation = make_conversation(
        client_user, S.EN_COURS_AGENT, agent_id=agent_user.id
    )

    response = client.post(
        f"/api/conversations/{conversation.id}/messages",
        json={"content": "Bonjour, je regarde votre dossier."},
        headers=auth_headers(agent_user),
    )

    assert response.status_code == 201
    assert response.json()[0]["sender"] == "agent"
    [event] = bus_events
    assert event.type is EventType.MESSAGE_SENT
    assert event.actor_role is ActorRole.AGENT
    assert event.data["sender"] == "agent"


def test_agent_cannot_reply_before_taking_the_conversation(
    client: TestClient,
    db: Session,
    client_user: User,
    agent_user: User,
    make_conversation,
) -> None:
    conversation = make_conversation(client_user, S.EN_ATTENTE_AGENT)
    db.add(
        Escalation(conversation_id=conversation.id, reason=EscalationReason.COMPLAIN)
    )
    db.commit()

    response = client.post(
        f"/api/conversations/{conversation.id}/messages",
        json={"content": "Bonjour"},
        headers=auth_headers(agent_user),
    )

    assert response.status_code == 403


def test_admin_does_not_post_messages(
    client: TestClient, client_user: User, admin_user: User, make_conversation
) -> None:
    conversation = make_conversation(client_user)
    response = client.post(
        f"/api/conversations/{conversation.id}/messages",
        json={"content": "Bonjour"},
        headers=auth_headers(admin_user),
    )
    assert response.status_code == 403


# --- Clôture et évaluation -------------------------------------------------------


def test_assigned_agent_closes_the_conversation(
    client: TestClient,
    db: Session,
    client_user: User,
    agent_user: User,
    make_conversation,
    bus_events: list[Event],
) -> None:
    conversation = make_conversation(
        client_user, S.EN_COURS_AGENT, agent_id=agent_user.id
    )
    escalation = Escalation(
        conversation_id=conversation.id,
        agent_id=agent_user.id,
        reason=EscalationReason.REQUEST_HUMAN,
        status=EscalationStatus.AFFECTEE,
    )
    db.add(escalation)
    db.commit()

    response = client.post(
        f"/api/conversations/{conversation.id}/close", headers=auth_headers(agent_user)
    )

    assert response.status_code == 200
    db.refresh(escalation)
    assert escalation.status is EscalationStatus.RESOLUE
    assert escalation.resolved_at is not None
    [event] = bus_events
    assert event.type is EventType.CONVERSATION_CLOSED
    assert event.data == {"closed_by": "agent"}


def test_other_agent_cannot_close(
    client: TestClient,
    client_user: User,
    agent_user: User,
    make_user,
    make_conversation,
) -> None:
    conversation = make_conversation(
        client_user, S.EN_COURS_AGENT, agent_id=agent_user.id
    )
    other_agent = make_user(UserRole.AGENT)

    response = client.post(
        f"/api/conversations/{conversation.id}/close", headers=auth_headers(other_agent)
    )

    assert response.status_code == 403


@pytest.mark.parametrize("state", [S.EN_COURS_BOT, S.CLARIFICATION])
def test_client_ends_their_conversation_while_the_bot_answers(
    client: TestClient,
    client_user: User,
    make_conversation,
    bus_events: list[Event],
    state: ConversationState,
) -> None:
    """Terminer sans dire « au revoir » : bouton de l'interface, sans passer par Rasa."""
    conversation = make_conversation(client_user, state)

    response = client.post(
        f"/api/conversations/{conversation.id}/close", headers=auth_headers(client_user)
    )

    assert response.status_code == 200
    [event] = bus_events
    assert event.type is EventType.CONVERSATION_CLOSED
    assert (event.actor_role, event.actor_id) == (ActorRole.CLIENT, client_user.id)
    assert event.data == {"closed_by": "client"}


@pytest.mark.parametrize("state", [S.EN_ATTENTE_AGENT, S.EN_COURS_AGENT])
def test_client_cannot_end_a_conversation_handled_by_an_agent(
    client: TestClient,
    client_user: User,
    agent_user: User,
    make_conversation,
    bus_events: list[Event],
    state: ConversationState,
) -> None:
    conversation = make_conversation(client_user, state, agent_id=agent_user.id)

    response = client.post(
        f"/api/conversations/{conversation.id}/close", headers=auth_headers(client_user)
    )

    assert response.status_code == 409
    assert "conseiller" in response.json()["detail"]
    assert bus_events == []


def test_client_cannot_end_someone_else_conversation(
    client: TestClient, make_user: Callable[..., User], make_conversation
) -> None:
    conversation = make_conversation(make_user())
    response = client.post(
        f"/api/conversations/{conversation.id}/close", headers=auth_headers(make_user())
    )
    assert response.status_code == 403


def test_closing_a_waiting_conversation_is_refused(
    client: TestClient, client_user: User, admin_user: User, make_conversation
) -> None:
    conversation = make_conversation(client_user, S.EN_ATTENTE_AGENT)
    response = client.post(
        f"/api/conversations/{conversation.id}/close", headers=auth_headers(admin_user)
    )
    assert response.status_code == 409


def test_client_rates_a_resolved_conversation(
    client: TestClient, client_user: User, make_conversation, bus_events: list[Event]
) -> None:
    conversation = make_conversation(client_user, S.RESOLUE)
    url = f"/api/conversations/{conversation.id}/feedback"

    response = client.post(
        url, json={"satisfaction": 4}, headers=auth_headers(client_user)
    )

    assert response.status_code == 200
    assert response.json()["satisfaction"] == 4
    [event] = bus_events
    assert event.type is EventType.FEEDBACK_SUBMITTED
    assert event.data == {"satisfaction": 4}

    again = client.post(
        url, json={"satisfaction": 5}, headers=auth_headers(client_user)
    )
    assert again.status_code == 409


@pytest.mark.parametrize("satisfaction", [0, 6])
def test_feedback_is_between_1_and_5(
    client: TestClient, client_user: User, make_conversation, satisfaction: int
) -> None:
    conversation = make_conversation(client_user, S.RESOLUE)
    response = client.post(
        f"/api/conversations/{conversation.id}/feedback",
        json={"satisfaction": satisfaction},
        headers=auth_headers(client_user),
    )
    assert response.status_code == 422


def test_feedback_before_resolution_is_refused(
    client: TestClient, client_user: User, make_conversation
) -> None:
    conversation = make_conversation(client_user, S.EN_COURS_BOT)
    response = client.post(
        f"/api/conversations/{conversation.id}/feedback",
        json={"satisfaction": 5},
        headers=auth_headers(client_user),
    )
    assert response.status_code == 409

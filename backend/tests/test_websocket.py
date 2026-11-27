"""Tests du WebSocket : authentification, salles par rôle, diffusion des événements du bus,
messages envoyés par le navigateur, indicateur de saisie et erreurs.

`drain()` envoie un `ping` et lit jusqu'au `pong` : tout ce que le serveur a envoyé
avant est renvoyé, sans risque d'attendre indéfiniment un message qui n'arrive pas.
"""

from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from starlette.testclient import WebSocketTestSession
from starlette.websockets import WebSocketDisconnect

from app.domain.state_machine import ConversationState
from app.models import Conversation, Escalation, EscalationReason, User, UserRole
from app.ws.manager import manager
from tests.conftest import FakeRasa, auth_headers

S = ConversationState

pytestmark = pytest.mark.usefixtures("live_bus")


def ws_url(user: User) -> str:
    token = auth_headers(user)["Authorization"].removeprefix("Bearer ")
    return f"/ws?token={token}"


def drain(ws: WebSocketTestSession) -> list[dict[str, Any]]:
    ws.send_json({"type": "ping"})
    received = []
    while (message := ws.receive_json())["type"] != "pong":
        received.append(message)
    return received


def types(messages: list[dict[str, Any]]) -> list[str]:
    return [message["type"] for message in messages]


@pytest.fixture
def client_user(make_user: Callable[..., User]) -> User:
    return make_user(UserRole.CLIENT)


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


# --- Authentification et salles --------------------------------------------------


@pytest.mark.parametrize("url", ["/ws", "/ws?token=pas-un-jeton"])
def test_connection_without_valid_token_is_refused(
    client: TestClient, url: str
) -> None:
    with pytest.raises(WebSocketDisconnect) as error, client.websocket_connect(url):
        pass
    assert error.value.code == 4401


def test_deactivated_user_is_refused(
    client: TestClient, db: Session, make_user: Callable[..., User]
) -> None:
    user = make_user(UserRole.CLIENT)
    user.is_active = False
    db.commit()
    with pytest.raises(WebSocketDisconnect), client.websocket_connect(ws_url(user)):
        pass


def test_rooms_depend_on_the_role(
    client: TestClient, make_user: Callable[..., User], make_conversation
) -> None:
    customer, agent, admin = (
        make_user(UserRole.CLIENT),
        make_user(UserRole.AGENT),
        make_user(UserRole.ADMIN),
    )
    active = make_conversation(customer, S.EN_COURS_AGENT, agent_id=agent.id)
    make_conversation(customer, S.FERMEE, agent_id=agent.id)  # terminée : pas de salle

    expected = {
        customer: [f"conversation:{active.id}"],
        agent: [f"conversation:{active.id}", "role:agent"],
        admin: ["role:admin"],
    }
    for user, rooms in expected.items():
        with client.websocket_connect(ws_url(user)) as ws:
            ready = ws.receive_json()
            assert ready["type"] == "connection.ready"
            assert ready["data"]["user"]["id"] == user.id
            assert ready["data"]["rooms"] == rooms


def test_disconnection_cleans_up(client: TestClient, client_user: User) -> None:
    with client.websocket_connect(ws_url(client_user)) as ws:
        ws.receive_json()
        assert manager.connection_count == 1
    assert manager.connection_count == 0


# --- Diffusion des événements du bus ---------------------------------------------


def test_client_chats_over_the_websocket(
    client: TestClient, client_user: User, make_conversation, fake_rasa: FakeRasa
) -> None:
    conversation = make_conversation(client_user, S.NOUVELLE)
    fake_rasa.reply("Comptez 24 à 48 h.", intent="ask_faq")

    with client.websocket_connect(ws_url(client_user)) as ws:
        ws.receive_json()
        ws.send_json(
            {
                "type": "message.send",
                "conversation_id": conversation.id,
                "data": {"content": "Délais de livraison ?"},
            }
        )
        received = drain(ws)

    assert types(received) == [
        "message.received",
        "conversation.state_changed",
        "message.sent",
    ]
    client_msg, state, bot_msg = received
    assert client_msg["data"]["message"]["sender"] == "client"
    assert client_msg["actor"] == {"role": "client", "id": client_user.id}
    assert state["data"]["to"] == "EN_COURS_BOT"
    assert state["data"]["conversation"]["state"] == "EN_COURS_BOT"
    assert bot_msg["data"]["message"]["content"] == "Comptez 24 à 48 h."
    assert bot_msg["conversation_id"] == conversation.id


def test_opening_joins_the_client_room_and_notifies_admins(
    client: TestClient, client_user: User, make_user: Callable[..., User]
) -> None:
    admin = make_user(UserRole.ADMIN)
    with (
        client.websocket_connect(ws_url(client_user)) as client_ws,
        client.websocket_connect(ws_url(admin)) as admin_ws,
    ):
        assert client_ws.receive_json()["data"]["rooms"] == []
        admin_ws.receive_json()

        response = client.post("/api/conversations", headers=auth_headers(client_user))
        conversation_id = response.json()["id"]
        client.post(
            f"/api/conversations/{conversation_id}/messages",
            json={"content": "Bonjour"},
            headers=auth_headers(client_user),
        )

        assert "message.received" in types(drain(client_ws))
        admin_events = drain(admin_ws)

    assert admin_events[0]["type"] == "session.started"
    assert admin_events[0]["conversation_id"] == conversation_id
    assert "message.received" not in types(
        admin_events
    )  # salle de conversation seulement


def test_escalation_reaches_agents_and_the_assigned_agent_joins_the_room(
    client: TestClient,
    client_user: User,
    make_user: Callable[..., User],
    make_conversation,
    fake_rasa: FakeRasa,
) -> None:
    agent = make_user(UserRole.AGENT, is_available=True)
    conversation = make_conversation(client_user)
    fake_rasa.reply(
        "Je vous mets en relation avec un conseiller.", intent="request_human"
    )

    with client.websocket_connect(ws_url(agent)) as agent_ws:
        agent_ws.receive_json()
        client.post(
            f"/api/conversations/{conversation.id}/messages",
            json={"content": "Un conseiller svp"},
            headers=auth_headers(client_user),
        )
        received = drain(agent_ws)

    # la cause arrive toujours avant ses conséquences
    assert types(received) == [
        "conversation.state_changed",  # EN_COURS_BOT → EN_ATTENTE_AGENT
        "conversation.escalated",
        "agent.assigned",
        "conversation.state_changed",  # EN_ATTENTE_AGENT → EN_COURS_AGENT
        "message.sent",
    ]
    states = [
        m["data"]["to"] for m in received if m["type"] == "conversation.state_changed"
    ]
    assert states == ["EN_ATTENTE_AGENT", "EN_COURS_AGENT"]
    escalated = next(m for m in received if m["type"] == "conversation.escalated")
    assert escalated["data"]["escalation"]["reason"] == "request_human"
    assigned = next(m for m in received if m["type"] == "agent.assigned")
    assert assigned["data"]["agent_id"] == agent.id
    assert assigned["data"]["conversation"]["agent"]["id"] == agent.id
    # l'agent est entré dans la salle : il reçoit la réponse du bot qui suit
    assert received[-1]["type"] == "message.sent"
    assert received[-1]["data"]["message"]["sender"] == "bot"


def test_agent_reply_over_websocket_reaches_the_client(
    client: TestClient,
    client_user: User,
    make_user: Callable[..., User],
    make_conversation,
) -> None:
    agent = make_user(UserRole.AGENT)
    conversation = make_conversation(client_user, S.EN_COURS_AGENT, agent_id=agent.id)

    with (
        client.websocket_connect(ws_url(client_user)) as client_ws,
        client.websocket_connect(ws_url(agent)) as agent_ws,
    ):
        client_ws.receive_json()
        agent_ws.receive_json()
        agent_ws.send_json(
            {
                "type": "message.send",
                "conversation_id": conversation.id,
                "data": {"content": "Bonjour, je regarde votre dossier."},
            }
        )
        agent_echo = drain(agent_ws)
        to_client = drain(client_ws)

    assert types(agent_echo) == ["message.sent"]
    [message] = to_client
    assert message["type"] == "message.sent"
    assert message["data"]["message"]["sender"] == "agent"
    assert message["actor"] == {"role": "agent", "id": agent.id}


def test_agent_close_is_pushed_to_the_client(
    client: TestClient,
    client_user: User,
    make_user: Callable[..., User],
    make_conversation,
) -> None:
    agent = make_user(UserRole.AGENT)
    conversation = make_conversation(client_user, S.EN_COURS_AGENT, agent_id=agent.id)

    with client.websocket_connect(ws_url(client_user)) as client_ws:
        client_ws.receive_json()
        client.post(
            f"/api/conversations/{conversation.id}/close", headers=auth_headers(agent)
        )
        received = drain(client_ws)

    assert types(received) == ["conversation.closed", "conversation.state_changed"]
    assert received[1]["data"]["conversation"]["state"] == "RESOLUE"


# --- Indicateur de saisie et salles à la demande ---------------------------------


def test_typing_is_relayed_to_the_others_only(
    client: TestClient,
    client_user: User,
    make_user: Callable[..., User],
    make_conversation,
) -> None:
    agent = make_user(UserRole.AGENT)
    conversation = make_conversation(client_user, S.EN_COURS_AGENT, agent_id=agent.id)

    with (
        client.websocket_connect(ws_url(client_user)) as client_ws,
        client.websocket_connect(ws_url(agent)) as agent_ws,
    ):
        client_ws.receive_json()
        agent_ws.receive_json()
        client_ws.send_json(
            {"type": "typing.start", "conversation_id": conversation.id}
        )
        assert drain(client_ws) == []
        [typing] = drain(agent_ws)

    assert typing["type"] == "typing.start"
    assert typing["data"] == {
        "user_id": client_user.id,
        "name": client_user.name,
        "role": "client",
    }


def test_agent_can_follow_a_waiting_conversation_but_not_an_unrelated_one(
    client: TestClient,
    db: Session,
    client_user: User,
    make_user: Callable[..., User],
    make_conversation,
) -> None:
    agent = make_user(UserRole.AGENT)
    waiting = make_conversation(client_user, S.EN_ATTENTE_AGENT)
    db.add(Escalation(conversation_id=waiting.id, reason=EscalationReason.COMPLAIN))
    db.commit()
    unrelated = make_conversation(make_user())

    with client.websocket_connect(ws_url(agent)) as ws:
        ws.receive_json()
        ws.send_json({"type": "conversation.join", "conversation_id": waiting.id})
        ws.send_json({"type": "conversation.join", "conversation_id": unrelated.id})
        joined, refused = drain(ws)
        ws.send_json({"type": "conversation.leave", "conversation_id": waiting.id})
        [left] = drain(ws)

    assert (joined["type"], joined["conversation_id"]) == (
        "conversation.joined",
        waiting.id,
    )
    assert refused["type"] == "error"
    assert refused["data"]["detail"] == "Vous n'avez pas accès à cette conversation"
    assert left["type"] == "conversation.left"


# --- Erreurs ---------------------------------------------------------------------


def test_invalid_requests_get_an_error_envelope(
    client: TestClient,
    client_user: User,
    make_user: Callable[..., User],
    make_conversation,
) -> None:
    conversation = make_conversation(client_user)
    closed = make_conversation(make_user(), S.FERMEE)
    other_closed_owner = closed.client_id

    with client.websocket_connect(ws_url(client_user)) as ws:
        ws.receive_json()
        ws.send_text("pas du json")
        ws.send_json({"type": "inconnu", "conversation_id": conversation.id})
        ws.send_json({"type": "message.send", "data": {"content": "Bonjour"}})
        ws.send_json(
            {
                "type": "message.send",
                "conversation_id": conversation.id,
                "data": {"content": "  "},
            }
        )
        ws.send_json({"type": "typing.start", "conversation_id": closed.id})
        errors = drain(ws)

    assert types(errors) == ["error"] * 5
    details = [e["data"]["detail"] for e in errors]
    assert details[0] == "JSON invalide"
    assert details[1] == "Type de message inconnu : inconnu"
    assert "conversation_id" in details[2]
    assert errors[3]["data"]["request"] == "message.send"
    assert details[4] == "Rejoignez d'abord cette conversation"
    assert other_closed_owner != client_user.id


def test_message_in_an_ended_conversation_is_refused(
    client: TestClient, client_user: User, make_conversation
) -> None:
    make_conversation(client_user, S.FERMEE)
    ended = make_conversation(client_user, S.ABANDONNEE)

    with client.websocket_connect(ws_url(client_user)) as ws:
        ws.receive_json()
        ws.send_json(
            {
                "type": "message.send",
                "conversation_id": ended.id,
                "data": {"content": "Allô ?"},
            }
        )
        [error] = drain(ws)

    assert error["type"] == "error"
    assert error["data"]["state"] == "ABANDONNEE"
    assert error["data"]["event"] == "message.received"


def test_admin_cannot_post_messages(
    client: TestClient,
    client_user: User,
    make_user: Callable[..., User],
    make_conversation,
) -> None:
    conversation = make_conversation(client_user)
    admin = make_user(UserRole.ADMIN)

    with client.websocket_connect(ws_url(admin)) as ws:
        ws.receive_json()
        ws.send_json(
            {
                "type": "message.send",
                "conversation_id": conversation.id,
                "data": {"content": "Bonjour"},
            }
        )
        [error] = drain(ws)

    assert (
        error["data"]["detail"]
        == "Un administrateur ne participe pas aux conversations"
    )

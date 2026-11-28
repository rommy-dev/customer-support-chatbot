"""Cas rares et concurrents que les tests par fonctionnalité ne traversent pas (tâche 3.4)."""

import asyncio
from collections.abc import Callable
from datetime import timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.core.database import now
from app.domain.state_machine import ConversationState as S
from app.events import Event, EventType, event_bus
from app.main import app
from app.models import (
    Conversation,
    Escalation,
    EscalationReason,
    EscalationStatus,
    User,
    UserRole,
)
from app.services import conversation_service, escalation_service, message_service
from app.services.errors import ConflictError, ForbiddenError
from app.services.session_watcher import expire_idle_conversations
from app.ws.manager import ConnectionManager, Peer
from tests.conftest import FakeRasa, auth_headers
from tests.test_websocket import drain, ws_url


def add_conversation(
    db: Session, client: User, state: S, **fields: Any
) -> Conversation:
    conversation = Conversation(client_id=client.id, state=state, **fields)
    db.add(conversation)
    db.commit()
    return conversation


def add_escalation(db: Session, conversation: Conversation) -> Escalation:
    escalation = Escalation(
        conversation_id=conversation.id, reason=EscalationReason.REQUEST_HUMAN.value
    )
    db.add(escalation)
    db.commit()
    return escalation


def test_rm4_simultaneous_opening_returns_the_existing_conversation(
    db: Session, make_user: Callable[..., User], monkeypatch: pytest.MonkeyPatch
) -> None:
    customer = make_user(UserRole.CLIENT)
    existing = add_conversation(db, customer, S.EN_COURS_BOT)
    real_lookup = conversation_service.get_active_for_client
    answers = iter([None])  # la première lecture « rate » l'autre ouverture

    monkeypatch.setattr(
        conversation_service,
        "get_active_for_client",
        lambda session, client_id: next(answers, real_lookup(session, client_id)),
    )

    conversation, created = asyncio.run(
        conversation_service.open_or_resume(db, customer)
    )

    assert (conversation.id, created) == (existing.id, False)


def test_only_the_participants_can_act_on_a_conversation(
    db: Session, make_user: Callable[..., User], fake_rasa: FakeRasa
) -> None:
    owner, intruder = make_user(UserRole.CLIENT), make_user(UserRole.CLIENT)
    agent, other_agent = make_user(UserRole.AGENT), make_user(UserRole.AGENT)
    conversation = add_conversation(db, owner, S.EN_COURS_AGENT, agent_id=agent.id)

    attempts = [
        conversation_service.close(db, conversation, actor=intruder),
        conversation_service.close(db, conversation, actor=other_agent),
        conversation_service.submit_feedback(db, conversation, intruder, 5),
        message_service.handle_client_message(
            db, conversation, intruder, "coucou", fake_rasa
        ),
        message_service.post_agent_message(db, conversation, other_agent, "coucou"),
    ]
    for attempt in attempts:
        with pytest.raises(ForbiddenError):
            asyncio.run(attempt)

    assert conversation.state is S.EN_COURS_AGENT
    assert fake_rasa.calls == []


def test_inactive_agent_cannot_take_an_escalation(
    db: Session, make_user: Callable[..., User]
) -> None:
    conversation = add_conversation(db, make_user(UserRole.CLIENT), S.EN_ATTENTE_AGENT)
    escalation = add_escalation(db, conversation)
    agent = make_user(UserRole.AGENT)
    agent.is_active = False
    db.commit()

    with pytest.raises(ConflictError):
        asyncio.run(escalation_service.assign(db, escalation, agent, mode="manuel"))
    assert escalation.status is EscalationStatus.EN_ATTENTE


def test_queue_goes_on_when_an_escalation_is_taken_meanwhile(
    db: Session, make_user: Callable[..., User], monkeypatch: pytest.MonkeyPatch
) -> None:
    make_user(UserRole.AGENT, is_available=True)
    first, second = (
        add_escalation(
            db,
            add_conversation(db, make_user(UserRole.CLIENT), S.EN_ATTENTE_AGENT),
        )
        for _ in range(2)
    )

    async def assign(_db: Session, escalation: Escalation, _agent: User, *, mode: str):
        if escalation.id == first.id:
            raise ConflictError("déjà prise")
        return escalation

    monkeypatch.setattr(escalation_service, "assign", assign)

    assigned = asyncio.run(escalation_service.process_queue(db))

    assert [escalation.id for escalation in assigned] == [second.id]


def test_staff_filters_escalations_by_agent(
    client: TestClient, db: Session, make_user: Callable[..., User]
) -> None:
    agent = make_user(UserRole.AGENT)
    mine = add_escalation(
        db, add_conversation(db, make_user(UserRole.CLIENT), S.EN_COURS_AGENT)
    )
    mine.agent_id = agent.id
    add_escalation(
        db, add_conversation(db, make_user(UserRole.CLIENT), S.EN_ATTENTE_AGENT)
    )
    db.commit()

    listed = client.get(
        f"/api/escalations?agent_id={agent.id}", headers=auth_headers(agent)
    ).json()

    assert [item["id"] for item in listed] == [mine.id]


def test_escalation_without_bot_reply_announces_the_advisor(
    client: TestClient,
    make_user: Callable[..., User],
    fake_rasa: FakeRasa,
    live_bus: None,
) -> None:
    headers = auth_headers(make_user(UserRole.CLIENT))
    conversation_id = client.post("/api/conversations", headers=headers).json()["id"]
    fake_rasa.reply(intent="request_human")  # aucune réponse de Rasa

    messages = client.post(
        f"/api/conversations/{conversation_id}/messages",
        headers=headers,
        json={"content": "un humain"},
    ).json()

    assert messages[-1]["sender"] == "bot"
    assert messages[-1]["content"] == message_service.ESCALATED_MESSAGE


def test_escalation_by_rasa_without_text_tells_the_client_to_wait(
    client: TestClient,
    make_user: Callable[..., User],
    fake_rasa: FakeRasa,
    live_bus: None,
) -> None:
    headers = auth_headers(make_user(UserRole.CLIENT))
    conversation_id = client.post("/api/conversations", headers=headers).json()["id"]
    # Rasa escalade (message custom) mais n'envoie aucun texte.
    fake_rasa.reply(intent="request_human", escalation_reason="request_human")

    messages = client.post(
        f"/api/conversations/{conversation_id}/messages",
        headers=headers,
        json={"content": "un humain"},
    ).json()

    assert messages[-1]["sender"] == "system"
    assert messages[-1]["content"] == message_service.WAITING_MESSAGE


def test_backend_escalation_replaces_a_stale_rephrase_request(
    client: TestClient,
    db: Session,
    make_user: Callable[..., User],
    fake_rasa: FakeRasa,
    live_bus: None,
) -> None:
    """Tracker Rasa reparti de zéro : 1re incompréhension pour Rasa, 2e pour le backend."""
    client_user = make_user(UserRole.CLIENT)
    conversation = Conversation(
        client_id=client_user.id,
        state=S.CLARIFICATION,
        fallback_count=1,
    )
    db.add(conversation)
    db.commit()
    fake_rasa.reply(
        "Je n'ai pas bien compris. Pouvez-vous reformuler votre question ?",
        intent="nlu_fallback",
        confidence=0.2,
    )

    messages = client.post(
        f"/api/conversations/{conversation.id}/messages",
        headers=auth_headers(client_user),
        json={"content": "azerty"},
    ).json()

    db.refresh(conversation)
    assert conversation.state is S.EN_ATTENTE_AGENT
    assert [m["sender"] for m in messages] == ["client", "bot"]
    assert messages[-1]["content"] == message_service.ESCALATED_MESSAGE


def test_events_about_an_unknown_conversation_are_ignored(
    live_bus: None, bus_events: list[Event]
) -> None:
    asyncio.run(
        event_bus.publish(
            Event(type=EventType.MESSAGE_RECEIVED, conversation_id=999, data={})
        )
    )

    assert [event.type for event in bus_events] == [EventType.MESSAGE_RECEIVED]


def test_agent_going_unavailable_assigns_nothing(
    db: Session, make_user: Callable[..., User], live_bus: None
) -> None:
    make_user(UserRole.AGENT, is_available=True)
    escalation = add_escalation(
        db, add_conversation(db, make_user(UserRole.CLIENT), S.EN_ATTENTE_AGENT)
    )

    asyncio.run(
        event_bus.publish(
            Event(
                type=EventType.AGENT_AVAILABILITY_CHANGED,
                data={"agent_id": 1, "is_available": False},
            )
        )
    )

    db.expire_all()
    assert escalation.status is EscalationStatus.EN_ATTENTE


def test_lost_websocket_is_removed_from_its_rooms() -> None:
    class DeadSocket:
        async def accept(self) -> None: ...

        async def send_json(self, _message: dict) -> None:
            raise RuntimeError("connexion fermée")

    manager = ConnectionManager()
    socket: Any = DeadSocket()

    async def scenario() -> None:
        await manager.connect(socket, Peer(1, UserRole.AGENT, "Fanja"))
        await manager.broadcast(["role:agent"], {"type": "test"})

    asyncio.run(scenario())

    assert manager.rooms_of(socket) == set()


def test_account_deactivated_while_connected_cannot_write(
    client: TestClient, db: Session, make_user: Callable[..., User], live_bus: None
) -> None:
    customer = make_user(UserRole.CLIENT)
    conversation = add_conversation(db, customer, S.EN_COURS_BOT)

    with client.websocket_connect(ws_url(customer)) as ws:
        ws.receive_json()
        customer.is_active = False
        db.commit()
        ws.send_json(
            {
                "type": "message.send",
                "conversation_id": conversation.id,
                "data": {"content": "toujours là ?"},
            }
        )
        [error] = drain(ws)

    assert error["type"] == "error"
    assert "désactivé" in error["data"]["detail"]


def test_application_starts_and_stops_the_session_watcher(
    monkeypatch: pytest.MonkeyPatch, db: Session
) -> None:
    lifecycle: list[str] = []

    async def fake_watcher(_factory: object) -> None:
        lifecycle.append("started")
        try:
            await asyncio.Event().wait()
        finally:
            lifecycle.append("stopped")

    monkeypatch.setattr("app.main.run_session_watcher", fake_watcher)
    monkeypatch.setattr("app.main.SessionLocal", sessionmaker(bind=db.get_bind()))
    monkeypatch.setattr(app.state, "register_event_handlers", True)

    with TestClient(app) as running:
        assert running.get("/health").json() == {"status": "ok"}

    assert lifecycle == ["started", "stopped"]


def test_message_received_during_a_check_saves_the_conversation(
    db: Session, make_user: Callable[..., User]
) -> None:
    idle = now() - timedelta(minutes=30)
    first, second = (
        add_conversation(
            db, make_user(UserRole.CLIENT), S.EN_COURS_BOT, last_activity_at=idle
        )
        for _ in range(2)
    )

    def client_writes_in_the_second(_event: Event) -> None:
        second.last_activity_at = now()
        db.commit()

    event_bus.subscribe(EventType.SESSION_TIMEOUT, client_writes_in_the_second)
    factory = sessionmaker(bind=db.get_bind(), expire_on_commit=False)

    assert asyncio.run(expire_idle_conversations(factory)) == 1
    assert first.id < second.id  # la première expirée, la seconde épargnée

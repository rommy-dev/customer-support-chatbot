"""Tests d'intégration des abonnés du bus : journal (RM5), machine à états (RM1, RM3), affectation (RM2).

Les vrais abonnés sont branchés sur la base de test (`live_bus`) : chaque scénario passe
par l'API, le pipeline, le bus, puis les abonnés, comme en production.
"""

from collections.abc import Callable
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import now
from app.domain.state_machine import ConversationState
from app.events import ActorRole, Event, EventType, event_bus
from app.models import (
    Conversation,
    ConversationEvent,
    Escalation,
    EscalationReason,
    EscalationStatus,
    User,
    UserRole,
)
from tests.conftest import FakeRasa, auth_headers

S = ConversationState
E = EventType

pytestmark = pytest.mark.usefixtures("live_bus")


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def client_user(make_user: Callable[..., User]) -> User:
    return make_user(UserRole.CLIENT)


def open_conversation(client: TestClient, user: User) -> Conversation | int:
    response = client.post("/api/conversations", headers=auth_headers(user))
    assert response.status_code == 201
    return response.json()["id"]


def send(client: TestClient, conversation_id: int, user: User, text: str) -> list[dict]:
    response = client.post(
        f"/api/conversations/{conversation_id}/messages",
        json={"content": text},
        headers=auth_headers(user),
    )
    assert response.status_code == 201, response.text
    return response.json()


def journal(db: Session, conversation_id: int) -> list[ConversationEvent]:
    db.expire_all()
    return list(
        db.scalars(
            select(ConversationEvent)
            .where(ConversationEvent.conversation_id == conversation_id)
            .order_by(ConversationEvent.id)
        )
    )


def transitions(db: Session, conversation_id: int) -> list[tuple[str | None, str]]:
    return [
        (row.payload["from"], row.payload["to"])
        for row in journal(db, conversation_id)
        if row.type == E.CONVERSATION_STATE_CHANGED
    ]


def state_of(db: Session, conversation_id: int) -> Conversation:
    db.expire_all()
    return db.get(Conversation, conversation_id)


# --- Journal (RM5) ---------------------------------------------------------------


def test_opening_is_journaled_with_its_author(
    client: TestClient, db: Session, client_user: User
) -> None:
    conversation_id = open_conversation(client, client_user)

    rows = journal(db, conversation_id)
    assert [row.type for row in rows] == [
        E.SESSION_STARTED,
        E.CONVERSATION_STATE_CHANGED,
    ]
    assert (rows[0].actor_role, rows[0].actor_id) == (ActorRole.CLIENT, client_user.id)
    assert rows[1].actor_role is ActorRole.SYSTEM
    assert rows[1].payload == {
        "from": None,
        "to": "NOUVELLE",
        "trigger": "session.started",
    }


def test_first_message_moves_to_bot_and_is_journaled_in_order(
    client: TestClient, db: Session, client_user: User, fake_rasa: FakeRasa
) -> None:
    conversation_id = open_conversation(client, client_user)
    fake_rasa.reply("Comptez 24 à 48 h à Antananarivo.", intent="ask_faq")

    send(client, conversation_id, client_user, "Délais de livraison ?")

    assert state_of(db, conversation_id).state is S.EN_COURS_BOT
    assert [row.type for row in journal(db, conversation_id)][2:] == [
        E.MESSAGE_RECEIVED,
        E.CONVERSATION_STATE_CHANGED,  # NOUVELLE → EN_COURS_BOT
        E.NLU_UNDERSTOOD,
        E.MESSAGE_SENT,
    ]


@pytest.mark.anyio
async def test_refused_transition_is_not_journaled(
    db: Session, client_user: User
) -> None:
    conversation = Conversation(client_id=client_user.id, state=S.EN_COURS_BOT)
    db.add(conversation)
    db.commit()

    # Un agent ne peut pas être affecté sans escalade : refusé, donc absent du journal.
    await event_bus.publish(
        Event(
            type=E.AGENT_ASSIGNED, conversation_id=conversation.id, data={"agent_id": 1}
        )
    )

    assert journal(db, conversation.id) == []
    assert state_of(db, conversation.id).state is S.EN_COURS_BOT


# --- RM1 + RM2 : escalade et affectation ------------------------------------------


def test_two_misunderstandings_escalate_to_the_available_agent(
    client: TestClient,
    db: Session,
    client_user: User,
    make_user: Callable[..., User],
    fake_rasa: FakeRasa,
) -> None:
    agent = make_user(UserRole.AGENT, is_available=True)
    conversation_id = open_conversation(client, client_user)
    fake_rasa.reply("Pouvez-vous reformuler ?", intent="nlu_fallback", confidence=0.2)
    fake_rasa.reply(
        "Je vous mets en relation avec un conseiller.",
        intent="nlu_fallback",
        confidence=0.1,
        escalation_reason="low_confidence",
    )

    send(client, conversation_id, client_user, "hmm")
    assert state_of(db, conversation_id).state is S.CLARIFICATION
    send(client, conversation_id, client_user, "azerty")

    conversation = state_of(db, conversation_id)
    assert conversation.state is S.EN_COURS_AGENT
    assert conversation.agent_id == agent.id
    [escalation] = conversation.escalations
    assert escalation.reason == EscalationReason.LOW_CONFIDENCE
    assert escalation.status is EscalationStatus.AFFECTEE
    assert escalation.agent_id == agent.id

    assert transitions(db, conversation_id) == [
        (None, "NOUVELLE"),
        ("NOUVELLE", "EN_COURS_BOT"),
        ("EN_COURS_BOT", "CLARIFICATION"),
        ("CLARIFICATION", "EN_ATTENTE_AGENT"),
        ("EN_ATTENTE_AGENT", "EN_COURS_AGENT"),
    ]
    types = [row.type for row in journal(db, conversation_id)]
    assert types.index(E.CONVERSATION_ESCALATED) < types.index(E.AGENT_ASSIGNED)
    assigned = next(
        r for r in journal(db, conversation_id) if r.type == E.AGENT_ASSIGNED
    )
    assert assigned.payload["mode"] == "auto"
    assert assigned.actor_role is ActorRole.SYSTEM


def test_api_returns_the_state_written_by_the_subscribers(
    client: TestClient, client_user: User, make_user, fake_rasa: FakeRasa
) -> None:
    make_user(UserRole.AGENT, is_available=True)
    conversation_id = open_conversation(client, client_user)
    fake_rasa.reply("Je vous mets en relation.", intent="request_human")
    send(client, conversation_id, client_user, "Un conseiller svp")

    body = client.get(
        f"/api/conversations/{conversation_id}", headers=auth_headers(client_user)
    ).json()

    assert body["state"] == "EN_COURS_AGENT"
    assert body["agent"]["role"] == "agent"


def test_without_agent_the_escalation_waits_until_one_becomes_available(
    client: TestClient,
    db: Session,
    client_user: User,
    make_user: Callable[..., User],
    fake_rasa: FakeRasa,
) -> None:
    agent = make_user(UserRole.AGENT, is_available=False)
    conversation_id = open_conversation(client, client_user)
    fake_rasa.reply("Je suis désolé.", intent="complain")

    send(client, conversation_id, client_user, "Colis cassé, c'est inadmissible")

    conversation = state_of(db, conversation_id)
    assert conversation.state is S.EN_ATTENTE_AGENT
    [escalation] = conversation.escalations
    assert (escalation.reason, escalation.status) == (
        "complain",
        EscalationStatus.EN_ATTENTE,
    )

    response = client.patch(
        "/api/agents/me/availability",
        json={"is_available": True},
        headers=auth_headers(agent),
    )
    assert response.status_code == 200

    conversation = state_of(db, conversation_id)
    assert conversation.state is S.EN_COURS_AGENT
    assert conversation.agent_id == agent.id
    # la disponibilité n'est pas liée à une conversation : non journalisée
    assert E.AGENT_AVAILABILITY_CHANGED not in [
        r.type for r in journal(db, conversation_id)
    ]


def test_rm2_least_loaded_agent_then_oldest_assignment(
    client: TestClient,
    db: Session,
    make_user: Callable[..., User],
    fake_rasa: FakeRasa,
) -> None:
    busy = make_user(UserRole.AGENT, is_available=True)
    recent = make_user(UserRole.AGENT, is_available=True)
    older = make_user(UserRole.AGENT, is_available=True)

    # busy : une conversation active ; recent/older : aucune, mais déjà affectés par le passé
    for agent, state, days in (
        (busy, S.EN_COURS_AGENT, 0),
        (recent, S.FERMEE, 1),
        (older, S.FERMEE, 5),
    ):
        past = Conversation(client_id=make_user().id, state=state, agent_id=agent.id)
        db.add(
            Escalation(
                conversation=past,
                agent_id=agent.id,
                reason=EscalationReason.REQUEST_HUMAN,
                status=EscalationStatus.AFFECTEE,
                assigned_at=now() - timedelta(days=days),
            )
        )
    db.commit()

    first_client, second_client = make_user(), make_user()
    for user in (first_client, second_client):
        conversation_id = open_conversation(client, user)
        fake_rasa.reply("Je vous mets en relation.", intent="request_human")
        send(client, conversation_id, user, "Un humain svp")

    owners = {
        c.client_id: c.agent_id
        for c in db.scalars(
            select(Conversation).where(
                Conversation.client_id.in_([first_client.id, second_client.id])
            )
        )
    }
    # 1re escalade : recent et older à 0 conversation, older a l'affectation la plus ancienne.
    assert owners[first_client.id] == older.id
    # 2e : recent est seul à 0 conversation active.
    assert owners[second_client.id] == recent.id


def test_manual_take_moves_to_agent_state(
    client: TestClient,
    db: Session,
    client_user: User,
    make_user: Callable[..., User],
    fake_rasa: FakeRasa,
) -> None:
    agent = make_user(UserRole.AGENT, is_available=False)  # pas d'affectation auto
    conversation_id = open_conversation(client, client_user)
    fake_rasa.reply("Je vous mets en relation.", intent="request_human")
    send(client, conversation_id, client_user, "Un conseiller")
    [escalation] = state_of(db, conversation_id).escalations

    response = client.post(
        f"/api/escalations/{escalation.id}/take", headers=auth_headers(agent)
    )

    assert response.status_code == 200
    assert response.json()["conversation"]["state"] == "EN_COURS_AGENT"
    assigned = next(
        r for r in journal(db, conversation_id) if r.type == E.AGENT_ASSIGNED
    )
    assert (assigned.actor_role, assigned.actor_id) == (ActorRole.AGENT, agent.id)


# --- Fin de conversation ---------------------------------------------------------


def test_agent_close_then_feedback_ends_the_conversation(
    client: TestClient,
    db: Session,
    client_user: User,
    make_user: Callable[..., User],
    fake_rasa: FakeRasa,
) -> None:
    agent = make_user(UserRole.AGENT, is_available=True)
    conversation_id = open_conversation(client, client_user)
    fake_rasa.reply("Je vous mets en relation.", intent="request_human")
    send(client, conversation_id, client_user, "Un conseiller")
    send(client, conversation_id, agent, "Bonjour, c'est réglé.")

    closed = client.post(
        f"/api/conversations/{conversation_id}/close", headers=auth_headers(agent)
    )
    assert closed.status_code == 200
    assert closed.json()["state"] == "RESOLUE"
    assert closed.json()["ended_at"] is not None

    rated = client.post(
        f"/api/conversations/{conversation_id}/feedback",
        json={"satisfaction": 5},
        headers=auth_headers(client_user),
    )
    assert rated.json()["state"] == "FERMEE"
    assert transitions(db, conversation_id)[-2:] == [
        ("EN_COURS_AGENT", "RESOLUE"),
        ("RESOLUE", "FERMEE"),
    ]
    # RM4 : le client peut ouvrir une nouvelle conversation
    assert open_conversation(client, client_user) != conversation_id


def test_goodbye_resolves_the_conversation(
    client: TestClient, db: Session, client_user: User, fake_rasa: FakeRasa
) -> None:
    conversation_id = open_conversation(client, client_user)
    fake_rasa.reply("Au revoir !", intent="goodbye")

    send(client, conversation_id, client_user, "Au revoir")

    conversation = state_of(db, conversation_id)
    assert conversation.state is S.RESOLUE
    closed = next(
        r for r in journal(db, conversation_id) if r.type == E.CONVERSATION_CLOSED
    )
    assert closed.payload == {"closed_by": "bot"}


@pytest.mark.anyio
async def test_rm3_timeout_keeps_a_waiting_conversation_in_the_queue(
    db: Session, client_user: User
) -> None:
    """RM2 : une demande en attente d'un conseiller n'expire pas, même sans message."""
    conversation = Conversation(client_id=client_user.id, state=S.EN_ATTENTE_AGENT)
    escalation = Escalation(conversation=conversation, reason=EscalationReason.COMPLAIN)
    db.add(escalation)
    db.commit()

    await event_bus.publish(
        Event(
            type=E.SESSION_TIMEOUT,
            conversation_id=conversation.id,
            data={"inactive_minutes": 15},
        )
    )

    db.expire_all()
    assert conversation.state is S.EN_ATTENTE_AGENT
    assert conversation.ended_at is None
    assert escalation.status is EscalationStatus.EN_ATTENTE
    # Transition refusée : rien n'est journalisé (RM5).
    assert all(row.type != E.SESSION_TIMEOUT for row in journal(db, conversation.id))


@pytest.mark.anyio
async def test_understood_after_clarification_resets_the_counter(
    db: Session, client_user: User
) -> None:
    conversation = Conversation(
        client_id=client_user.id, state=S.CLARIFICATION, fallback_count=1
    )
    db.add(conversation)
    db.commit()

    await event_bus.publish(
        Event(type=E.NLU_UNDERSTOOD, conversation_id=conversation.id, data={})
    )

    db.expire_all()
    assert conversation.state is S.EN_COURS_BOT
    assert conversation.fallback_count == 0


def test_client_ends_the_conversation_then_rates_it(
    client: TestClient, db: Session, client_user: User, fake_rasa: FakeRasa
) -> None:
    conversation_id = open_conversation(client, client_user)
    send(client, conversation_id, client_user, "Bonjour")

    closed = client.post(
        f"/api/conversations/{conversation_id}/close", headers=auth_headers(client_user)
    )

    assert closed.json()["state"] == "RESOLUE"
    assert transitions(db, conversation_id)[-1] == ("EN_COURS_BOT", "RESOLUE")
    rated = client.post(
        f"/api/conversations/{conversation_id}/feedback",
        json={"satisfaction": 4},
        headers=auth_headers(client_user),
    )
    assert rated.json()["state"] == "FERMEE"

"""Tests de l'API des escalades et des agents : file, prise en charge, concurrence, disponibilité."""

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
    User,
    UserRole,
)
from tests.conftest import auth_headers

S = ConversationState


@pytest.fixture
def agent_user(make_user: Callable[..., User]) -> User:
    return make_user(UserRole.AGENT, is_available=True)


@pytest.fixture
def make_escalation(
    db: Session, make_user: Callable[..., User]
) -> Callable[..., Escalation]:
    def _make(
        state: ConversationState = S.EN_ATTENTE_AGENT,
        status: EscalationStatus = EscalationStatus.EN_ATTENTE,
        agent: User | None = None,
    ) -> Escalation:
        conversation = Conversation(
            client_id=make_user().id, state=state, agent_id=agent.id if agent else None
        )
        escalation = Escalation(
            conversation=conversation,
            reason=EscalationReason.LOW_CONFIDENCE,
            status=status,
            agent_id=agent.id if agent else None,
        )
        db.add(escalation)
        db.commit()
        return escalation

    return _make


# --- File d'attente --------------------------------------------------------------


def test_queue_lists_waiting_escalations_oldest_first(
    client: TestClient, agent_user: User, make_escalation
) -> None:
    first, second = make_escalation(), make_escalation()
    make_escalation(S.RESOLUE, EscalationStatus.RESOLUE)

    response = client.get(
        "/api/escalations?status=en_attente", headers=auth_headers(agent_user)
    )

    assert response.status_code == 200
    body = response.json()
    assert [e["id"] for e in body] == [first.id, second.id]
    assert body[0]["conversation"]["state"] == "EN_ATTENTE_AGENT"
    assert body[0]["conversation"]["client"]["role"] == "client"
    assert body[0]["reason"] == "low_confidence"


def test_clients_cannot_see_the_queue(
    client: TestClient, make_user: Callable[..., User]
) -> None:
    response = client.get("/api/escalations", headers=auth_headers(make_user()))
    assert response.status_code == 403


# --- Prise en charge -------------------------------------------------------------


def test_agent_takes_an_escalation(
    client: TestClient,
    db: Session,
    agent_user: User,
    make_escalation,
    bus_events: list[Event],
) -> None:
    escalation = make_escalation()

    response = client.post(
        f"/api/escalations/{escalation.id}/take", headers=auth_headers(agent_user)
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "affectee"
    assert body["agent"]["id"] == agent_user.id
    assert body["assigned_at"] is not None
    db.refresh(escalation.conversation)
    assert escalation.conversation.agent_id == agent_user.id

    [event] = bus_events
    assert event.type is EventType.AGENT_ASSIGNED
    assert event.conversation_id == escalation.conversation_id
    assert event.actor_role is ActorRole.AGENT
    assert event.data == {
        "escalation_id": escalation.id,
        "agent_id": agent_user.id,
        "mode": "manuel",
    }


def test_second_agent_gets_a_conflict(
    client: TestClient,
    agent_user: User,
    make_user: Callable[..., User],
    make_escalation,
) -> None:
    escalation = make_escalation()
    other_agent = make_user(UserRole.AGENT)
    url = f"/api/escalations/{escalation.id}/take"

    assert client.post(url, headers=auth_headers(agent_user)).status_code == 200
    second = client.post(url, headers=auth_headers(other_agent))

    assert second.status_code == 409


def test_escalation_of_an_abandoned_conversation_cannot_be_taken(
    client: TestClient, agent_user: User, make_escalation
) -> None:
    escalation = make_escalation(state=S.ABANDONNEE)
    response = client.post(
        f"/api/escalations/{escalation.id}/take", headers=auth_headers(agent_user)
    )
    assert response.status_code == 409


@pytest.mark.parametrize("role", [UserRole.CLIENT, UserRole.ADMIN])
def test_only_agents_take_escalations(
    client: TestClient, make_user: Callable[..., User], make_escalation, role: UserRole
) -> None:
    escalation = make_escalation()
    response = client.post(
        f"/api/escalations/{escalation.id}/take", headers=auth_headers(make_user(role))
    )
    assert response.status_code == 403


def test_unknown_escalation_is_404(client: TestClient, agent_user: User) -> None:
    response = client.post(
        "/api/escalations/999/take", headers=auth_headers(agent_user)
    )
    assert response.status_code == 404


# --- Agents ----------------------------------------------------------------------


def test_agent_changes_availability(
    client: TestClient, agent_user: User, bus_events: list[Event]
) -> None:
    response = client.patch(
        "/api/agents/me/availability",
        json={"is_available": False},
        headers=auth_headers(agent_user),
    )

    assert response.status_code == 200
    assert response.json()["is_available"] is False
    [event] = bus_events
    assert event.type is EventType.AGENT_AVAILABILITY_CHANGED
    assert event.conversation_id is None
    assert not event.is_journaled
    assert event.data == {"agent_id": agent_user.id, "is_available": False}


def test_client_has_no_availability(
    client: TestClient, make_user: Callable[..., User]
) -> None:
    response = client.patch(
        "/api/agents/me/availability",
        json={"is_available": True},
        headers=auth_headers(make_user()),
    )
    assert response.status_code == 403


def test_admin_lists_agents_with_their_load(
    client: TestClient,
    agent_user: User,
    make_user: Callable[..., User],
    make_escalation,
) -> None:
    make_escalation(S.EN_COURS_AGENT, EscalationStatus.AFFECTEE, agent=agent_user)
    make_escalation(S.FERMEE, EscalationStatus.RESOLUE, agent=agent_user)  # non active
    idle = make_user(UserRole.AGENT)
    admin = make_user(UserRole.ADMIN)

    response = client.get("/api/agents", headers=auth_headers(admin))

    assert response.status_code == 200
    loads = {agent["id"]: agent["active_conversations"] for agent in response.json()}
    assert loads == {agent_user.id: 1, idle.id: 0}


def test_agents_list_is_admin_only(client: TestClient, agent_user: User) -> None:
    assert (
        client.get("/api/agents", headers=auth_headers(agent_user)).status_code == 403
    )

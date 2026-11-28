"""Gestion des comptes par l'admin (tâche 3.2b) ; la création est testée dans test_auth.py."""

from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.domain.state_machine import ConversationState
from app.events import Event, EventType
from app.models import Conversation, User, UserRole
from tests.conftest import auth_headers

URL = "/api/admin/users"


def set_active(client: TestClient, admin: User, user_id: int, is_active: bool):
    return client.patch(
        f"{URL}/{user_id}", headers=auth_headers(admin), json={"is_active": is_active}
    )


def test_admin_lists_every_account_by_name(
    client: TestClient, make_user: Callable[..., User]
) -> None:
    admin = make_user(UserRole.ADMIN, name="Zo")
    make_user(UserRole.CLIENT, name="Aina")

    response = client.get(URL, headers=auth_headers(admin))

    assert response.status_code == 200
    assert [user["name"] for user in response.json()] == ["Aina", "Zo"]
    assert "password_hash" not in response.json()[0]


def test_deactivating_an_agent_blocks_it_until_reactivation(
    client: TestClient, make_user: Callable[..., User]
) -> None:
    admin = make_user(UserRole.ADMIN)
    agent = make_user(UserRole.AGENT, is_available=True)

    response = set_active(client, admin, agent.id, False)

    assert response.status_code == 200
    assert response.json()["is_active"] is False
    assert response.json()["is_available"] is False
    assert client.get("/api/auth/me", headers=auth_headers(agent)).status_code == 401

    assert set_active(client, admin, agent.id, True).json()["is_active"] is True
    assert client.get("/api/auth/me", headers=auth_headers(agent)).status_code == 200


def test_admin_cannot_deactivate_itself(
    client: TestClient, make_user: Callable[..., User]
) -> None:
    admin = make_user(UserRole.ADMIN)

    assert set_active(client, admin, admin.id, False).status_code == 409


def test_agent_with_a_running_conversation_cannot_be_deactivated(
    client: TestClient, make_user: Callable[..., User], db: Session
) -> None:
    admin = make_user(UserRole.ADMIN)
    agent = make_user(UserRole.AGENT)
    db.add(
        Conversation(
            client_id=make_user(UserRole.CLIENT).id,
            agent_id=agent.id,
            state=ConversationState.EN_COURS_AGENT,
        )
    )
    db.commit()

    assert set_active(client, admin, agent.id, False).status_code == 409
    db.refresh(agent)
    assert agent.is_active is True


@pytest.mark.parametrize(
    ("state", "allowed"),
    [
        (ConversationState.EN_COURS_BOT, True),
        (ConversationState.EN_ATTENTE_AGENT, False),
        (ConversationState.EN_COURS_AGENT, False),
        (ConversationState.FERMEE, True),
    ],
)
def test_client_is_kept_while_an_agent_is_involved(
    client: TestClient,
    make_user: Callable[..., User],
    db: Session,
    state: ConversationState,
    allowed: bool,
) -> None:
    admin = make_user(UserRole.ADMIN)
    customer = make_user(UserRole.CLIENT)
    db.add(Conversation(client_id=customer.id, state=state))
    db.commit()

    [listed] = [
        user
        for user in client.get(URL, headers=auth_headers(admin)).json()
        if user["id"] == customer.id
    ]

    assert (listed["deactivation_blocked"] is None) is allowed
    expected = 200 if allowed else 409
    assert set_active(client, admin, customer.id, False).status_code == expected


def test_admin_changes_the_availability_of_an_agent(
    client: TestClient,
    make_user: Callable[..., User],
    db: Session,
    bus_events: list[Event],
) -> None:
    admin = make_user(UserRole.ADMIN)
    agent = make_user(UserRole.AGENT)
    customer = make_user(UserRole.CLIENT)

    def change(user_id: int):
        return client.patch(
            f"{URL}/{user_id}/availability",
            headers=auth_headers(admin),
            json={"is_available": True},
        )

    response = change(agent.id)

    assert response.status_code == 200
    assert response.json()["is_available"] is True
    [event] = bus_events
    assert event.type is EventType.AGENT_AVAILABILITY_CHANGED
    assert event.actor_id == admin.id
    assert change(customer.id).status_code == 409
    set_active(client, admin, agent.id, False)
    assert change(agent.id).status_code == 409


def test_unknown_account_and_reserved_access(
    client: TestClient, make_user: Callable[..., User]
) -> None:
    admin = make_user(UserRole.ADMIN)
    agent = make_user(UserRole.AGENT)

    assert set_active(client, admin, 999, False).status_code == 404
    assert set_active(client, agent, admin.id, False).status_code == 403
    assert client.get(URL, headers=auth_headers(agent)).status_code == 403
    assert client.get(URL).status_code == 401

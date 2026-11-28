"""Journal des conversations consulté par l'admin (RM5, tâche 3.1)."""

from collections.abc import Callable

from fastapi.testclient import TestClient

from app.models import User, UserRole
from tests.conftest import FakeRasa, auth_headers


def test_admin_reads_the_events_of_a_conversation_in_order(
    client: TestClient,
    make_user: Callable[..., User],
    fake_rasa: FakeRasa,
    live_bus: None,
) -> None:
    customer = make_user(UserRole.CLIENT)
    admin = make_user(UserRole.ADMIN)
    headers = auth_headers(customer)
    conversation_id = client.post("/api/conversations", headers=headers).json()["id"]
    fake_rasa.reply("Livraison sous 48 h.", intent="ask_faq", confidence=0.93)
    client.post(
        f"/api/conversations/{conversation_id}/messages",
        headers=headers,
        json={"content": "Quels délais ?"},
    )

    response = client.get(
        f"/api/admin/conversations/{conversation_id}/events",
        headers=auth_headers(admin),
    )

    assert response.status_code == 200
    events = response.json()
    assert [event["id"] for event in events] == sorted(event["id"] for event in events)
    assert events[0]["type"] == "session.started"
    assert events[0]["actor_role"] == "client"
    assert events[0]["actor"] == {
        "id": customer.id,
        "name": customer.name,
        "role": "client",
    }
    received = next(event for event in events if event["type"] == "message.received")
    assert received["payload"]["content"] == "Quels délais ?"
    system = next(
        event for event in events if event["type"] == "conversation.state_changed"
    )
    assert system["actor_role"] == "system"
    assert system["actor"] is None


def test_journal_is_reserved_to_the_admin(
    client: TestClient, make_user: Callable[..., User]
) -> None:
    customer = make_user(UserRole.CLIENT)
    agent = make_user(UserRole.AGENT)
    conversation_id = client.post(
        "/api/conversations", headers=auth_headers(customer)
    ).json()["id"]
    url = f"/api/admin/conversations/{conversation_id}/events"

    assert client.get(url).status_code == 401
    assert client.get(url, headers=auth_headers(customer)).status_code == 403
    assert client.get(url, headers=auth_headers(agent)).status_code == 403


def test_unknown_conversation_returns_404(
    client: TestClient, make_user: Callable[..., User]
) -> None:
    admin = make_user(UserRole.ADMIN)

    response = client.get(
        "/api/admin/conversations/999/events", headers=auth_headers(admin)
    )

    assert response.status_code == 404

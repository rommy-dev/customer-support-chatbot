"""Jeton de suivi de commande confié à Rasa (tâche 3.3b)."""

from collections.abc import Callable

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_orders_token
from app.models import Order, User, UserRole
from tests.conftest import FakeRasa, auth_headers


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_orders_token_reads_only_the_orders_of_its_client(
    client: TestClient, make_user: Callable[..., User], db: Session
) -> None:
    owner, other = make_user(UserRole.CLIENT), make_user(UserRole.CLIENT)
    db.add(Order(id="CMD-00001", client_id=owner.id, amount=1000))
    db.commit()
    url = "/api/orders/CMD-00001"

    own = client.get(url, headers=bearer(create_orders_token(owner.id)))
    foreign = client.get(url, headers=bearer(create_orders_token(other.id)))

    assert own.status_code == 200
    assert foreign.status_code == 404


def test_orders_token_is_refused_everywhere_else(
    client: TestClient, make_user: Callable[..., User]
) -> None:
    headers = bearer(create_orders_token(make_user(UserRole.CLIENT).id))

    assert client.get("/api/auth/me", headers=headers).status_code == 401
    assert client.get("/api/orders", headers=headers).status_code == 401
    assert client.post("/api/conversations", headers=headers).status_code == 401


def test_client_message_carries_an_orders_token_to_rasa(
    client: TestClient, make_user: Callable[..., User], fake_rasa: FakeRasa
) -> None:
    customer = make_user(UserRole.CLIENT)
    headers = auth_headers(customer)
    conversation_id = client.post("/api/conversations", headers=headers).json()["id"]

    client.post(
        f"/api/conversations/{conversation_id}/messages",
        headers=headers,
        json={"content": "Où est ma commande ?"},
    )

    token = fake_rasa.metadata[-1]["orders_token"]
    assert client.get("/api/auth/me", headers=bearer(token)).status_code == 401
    assert (
        client.get("/api/orders/CMD-99999", headers=bearer(token)).status_code == 404
    )

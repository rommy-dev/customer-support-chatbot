"""Tests de l'API des commandes : un client ne voit que ses commandes, le service client voit tout."""

from collections.abc import Callable
from datetime import timedelta
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.database import now
from app.models import Order, OrderStatus, User, UserRole
from tests.conftest import auth_headers


@pytest.fixture
def orders(db: Session, make_user: Callable[..., User]) -> tuple[User, User]:
    alice, bob = make_user(), make_user()
    db.add_all(
        [
            Order(
                id="CMD-10001",
                client_id=alice.id,
                amount=Decimal(45000),
                ordered_at=now() - timedelta(days=5),
            ),
            Order(
                id="CMD-10002",
                client_id=alice.id,
                amount=Decimal(12000),
                status=OrderStatus.EXPEDIEE,
            ),
            Order(id="CMD-20001", client_id=bob.id, amount=Decimal(99000)),
        ]
    )
    db.commit()
    return alice, bob


def test_client_lists_only_their_orders_newest_first(
    client: TestClient, orders: tuple[User, User]
) -> None:
    alice, bob = orders

    response = client.get(
        f"/api/orders?client_id={bob.id}", headers=auth_headers(alice)
    )

    assert response.status_code == 200
    assert [o["id"] for o in response.json()] == ["CMD-10002", "CMD-10001"]


def test_client_reads_their_order(
    client: TestClient, orders: tuple[User, User]
) -> None:
    alice, _ = orders

    response = client.get("/api/orders/cmd-10002", headers=auth_headers(alice))

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == "CMD-10002"
    assert body["status"] == "expediee"
    assert Decimal(body["amount"]) == Decimal(12000)


def test_order_of_another_client_looks_unknown(
    client: TestClient, orders: tuple[User, User]
) -> None:
    alice, _ = orders
    response = client.get("/api/orders/CMD-20001", headers=auth_headers(alice))
    assert response.status_code == 404


@pytest.mark.parametrize("role", [UserRole.AGENT, UserRole.ADMIN])
def test_staff_reads_any_order_and_filters_by_client(
    client: TestClient,
    make_user: Callable[..., User],
    orders: tuple[User, User],
    role: UserRole,
) -> None:
    _, bob = orders
    headers = auth_headers(make_user(role))

    assert client.get("/api/orders/CMD-20001", headers=headers).status_code == 200
    filtered = client.get(f"/api/orders?client_id={bob.id}", headers=headers).json()
    assert [o["id"] for o in filtered] == ["CMD-20001"]
    assert len(client.get("/api/orders", headers=headers).json()) == 3


def test_unknown_order_is_404(client: TestClient, orders: tuple[User, User]) -> None:
    alice, _ = orders
    response = client.get("/api/orders/CMD-99999", headers=auth_headers(alice))
    assert response.status_code == 404
    assert response.json() == {"detail": "Commande introuvable"}

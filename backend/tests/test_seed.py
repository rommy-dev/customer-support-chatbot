"""Tests du script de seed : volume minimal, rôles présents, comptes utilisables."""

from collections import Counter

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.user import User, UserRole
from scripts.seed import DEMO_PASSWORDS, seed


def test_seed_creates_at_least_ten_users_with_every_role(db: Session) -> None:
    users = seed(db)

    roles = Counter(user.role for user in users)
    assert len(users) >= 10  # exigence du cahier : ≥ 10 enregistrements par table
    assert roles[UserRole.ADMIN] == 1
    assert roles[UserRole.AGENT] >= 2
    assert roles[UserRole.CLIENT] >= 5
    assert any(u.role is UserRole.AGENT and u.is_available for u in users)


def test_seed_can_be_run_twice(db: Session) -> None:
    first = len(seed(db))
    seed(db)

    assert db.scalar(select(func.count()).select_from(User)) == first


def test_demo_accounts_can_log_in(client: TestClient, db: Session) -> None:
    users = seed(db)

    for user in users:
        response = client.post(
            "/api/auth/login",
            json={"email": user.email, "password": DEMO_PASSWORDS[user.role]},
        )
        assert response.status_code == (200 if user.is_active else 403), user.email

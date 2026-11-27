"""Fixtures partagées : base SQLite en mémoire, client HTTP et utilisateurs par rôle."""

from collections.abc import Callable, Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import get_db
from app.core.config import settings
from app.core.database import Base
from app.core.security import create_access_token
from app.events import Event, event_bus
from app.main import app
from app.models.user import User, UserRole  # charge aussi tous les modèles
from app.services.user_service import create_user

TEST_PASSWORD = "motdepasse-test"


@pytest.fixture(autouse=True)
def _test_jwt_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    """Secret fixe et assez long : les tests ne dépendent pas du .env du développeur."""
    monkeypatch.setattr(settings, "jwt_secret", "secret-de-test-" * 4)


@pytest.fixture(autouse=True)
def _isolated_event_bus() -> Iterator[None]:
    """Le bus est global : chaque test repart sans abonné."""
    event_bus.clear()
    yield
    event_bus.clear()


@pytest.fixture
def bus_events() -> list[Event]:
    """Liste remplie avec chaque événement publié sur le bus pendant le test."""
    events: list[Event] = []
    event_bus.subscribe_all(events.append)
    return events


@pytest.fixture
def db() -> Iterator[Session]:
    """Base neuve pour chaque test, en mémoire (la vraie base n'est jamais touchée)."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,  # une seule connexion, sinon chaque connexion a sa base vide
    )
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture
def client(db: Session) -> Iterator[TestClient]:
    """Client HTTP dont les routes utilisent la base de test."""
    app.dependency_overrides[get_db] = lambda: db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def make_user(db: Session) -> Callable[..., User]:
    """Fabrique d'utilisateurs : `make_user(UserRole.AGENT, email="...")`."""
    counter = 0

    def _make_user(role: UserRole = UserRole.CLIENT, **overrides: object) -> User:
        nonlocal counter
        counter += 1
        fields: dict = {
            "name": f"{role.value.title()} {counter}",
            "email": f"{role.value}{counter}@test.com",
            "password": TEST_PASSWORD,
            "role": role,
        }
        fields.update(overrides)
        return create_user(db, **fields)

    return _make_user


def auth_headers(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(user.id, user.role.value)}"}

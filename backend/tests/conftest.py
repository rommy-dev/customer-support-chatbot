"""Fixtures partagées : base SQLite en mémoire, client HTTP, faux Rasa et utilisateurs par rôle."""

from collections import deque
from collections.abc import Callable, Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import get_db, get_session_factory
from app.core.config import settings
from app.core.database import Base
from app.core.security import create_access_token
from app.events import Event, event_bus
from app.events.handlers import register_handlers
from app.main import app
from app.models.user import User, UserRole  # charge aussi tous les modèles
from app.services.rasa_client import (
    BotReply,
    NluResult,
    QuickReply,
    RasaResponse,
    RasaUnavailableError,
    get_rasa_client,
)
from app.services.user_service import create_user
from app.ws.manager import manager as ws_manager

TEST_PASSWORD = "motdepasse-test"


@pytest.fixture(autouse=True)
def _test_jwt_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    """Secret fixe et assez long : les tests ne dépendent pas du .env du développeur."""
    monkeypatch.setattr(settings, "jwt_secret", "secret-de-test-" * 4)


@pytest.fixture(autouse=True)
def _isolated_event_bus() -> Iterator[None]:
    """Le bus est global : chaque test repart sans abonné."""
    event_bus.clear()
    ws_manager.clear()
    yield
    event_bus.clear()
    ws_manager.clear()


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


class FakeRasa:
    """Remplace le serveur Rasa : renvoie les réponses programmées avec `reply()`."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []
        self.metadata: list[dict[str, str] | None] = []
        self.down = False
        self._queue: deque[RasaResponse] = deque()

    def reply(
        self,
        *texts: str,
        intent: str = "ask_faq",
        confidence: float = 0.9,
        escalation_reason: str | None = None,
        buttons: list[tuple[str, str]] | None = None,
    ) -> None:
        """Programme la réponse au prochain message (les boutons vont sur la 1re réponse)."""
        quick = [QuickReply(title, payload) for title, payload in buttons or []]
        replies = [
            BotReply(text, quick if index == 0 else [])
            for index, text in enumerate(texts)
        ]
        self._queue.append(
            RasaResponse(replies, NluResult(intent, confidence), escalation_reason)
        )

    async def process(
        self, sender_id: str, text: str, metadata: dict[str, str] | None = None
    ) -> RasaResponse:
        self.calls.append((sender_id, text))
        self.metadata.append(metadata)
        if self.down:
            raise RasaUnavailableError("Rasa arrêté (test)")
        if self._queue:
            return self._queue.popleft()
        return RasaResponse([], NluResult("greet", 0.95))


@pytest.fixture
def fake_rasa() -> FakeRasa:
    return FakeRasa()


@pytest.fixture
def client(db: Session, fake_rasa: FakeRasa) -> Iterator[TestClient]:
    """Client HTTP dont les routes utilisent la base de test et le faux Rasa."""
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_rasa_client] = lambda: fake_rasa
    factory = sessionmaker(bind=db.get_bind(), autoflush=False, expire_on_commit=False)
    app.dependency_overrides[get_session_factory] = lambda: factory
    # Sans abonnés : la base réelle n'est jamais touchée et les tests unitaires
    # observent les seuls événements publiés. `live_bus` les branche sur la base de test.
    app.state.register_event_handlers = False
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    app.state.register_event_handlers = True


@pytest.fixture
def live_bus(db: Session) -> None:
    """Branche les vrais abonnés (journal, états, affectation) sur la base de test."""
    factory = sessionmaker(bind=db.get_bind(), autoflush=False, expire_on_commit=False)
    register_handlers(event_bus, factory, ws_manager)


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

"""Tests du seed : ≥ 10 lignes par table, cohérence avec la machine à états et les règles RM1–RM5."""

from collections import Counter
from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import Base, now
from app.domain.state_machine import ACTIVE_STATES, ConversationState, state_machine
from app.events import EventType
from app.models import (
    Conversation,
    ConversationEvent,
    Escalation,
    EscalationReason,
    EscalationStatus,
    Message,
    Order,
    User,
    UserRole,
)
from scripts.export_schema import build_schema
from scripts.seed import DEMO_PASSWORDS, SeedResult, count_rows, seed
from scripts.timeline import PROJECT_START

S = ConversationState


@pytest.fixture
def seeded(db: Session) -> SeedResult:
    return seed(db)


def test_every_table_has_at_least_ten_rows(db: Session, seeded: SeedResult) -> None:
    counts = count_rows(db)

    assert set(counts) == {
        "users",
        "orders",
        "conversations",
        "messages",
        "escalations",
        "conversation_events",
    }
    for table, count in counts.items():
        assert count >= 10, table  # exigence du cahier des charges


def test_users_cover_every_role(seeded: SeedResult) -> None:
    roles = Counter(user.role for user in seeded.users)

    assert roles[UserRole.ADMIN] == 2
    assert roles[UserRole.AGENT] >= 2
    assert roles[UserRole.CLIENT] >= 5
    assert any(u.role is UserRole.AGENT and u.is_available for u in seeded.users)
    assert any(u.role is UserRole.AGENT and not u.is_available for u in seeded.users)


def test_dates_stay_between_project_start_and_now(
    db: Session, seeded: SeedResult
) -> None:
    dates = []
    for table in Base.metadata.sorted_tables:
        for row in db.execute(select(table)).mappings():
            dates += [value for value in row.values() if isinstance(value, datetime)]

    assert dates
    assert min(dates) >= PROJECT_START
    assert max(dates) <= now()


def test_accounts_and_orders_precede_what_they_lead_to(
    db: Session, seeded: SeedResult
) -> None:
    for order in db.scalars(select(Order)):
        client_account = db.get(User, order.client_id)
        assert client_account.created_at <= order.ordered_at, order.id
        if order.delivered_at:
            assert order.ordered_at < order.delivered_at, order.id
    for conversation in seeded.conversations:
        client_account = db.get(User, conversation.client_id)
        assert client_account.created_at <= conversation.started_at, conversation.id
        if conversation.agent_id:
            agent = db.get(User, conversation.agent_id)
            assert agent.created_at <= conversation.started_at, conversation.id


def test_seed_can_be_run_twice(db: Session) -> None:
    seed(db)
    first = count_rows(db)
    seed(db)

    assert count_rows(db) == first


def test_demo_accounts_can_log_in(client: TestClient, seeded: SeedResult) -> None:
    for user in seeded.users:
        response = client.post(
            "/api/auth/login",
            json={"email": user.email, "password": DEMO_PASSWORDS[user.role]},
        )
        assert response.status_code == (200 if user.is_active else 403), user.email


def test_every_state_is_represented(seeded: SeedResult) -> None:
    states = {conversation.state for conversation in seeded.conversations}
    assert states == set(ConversationState)


def test_rm4_at_most_one_active_conversation_per_client(seeded: SeedResult) -> None:
    active = Counter(
        c.client_id for c in seeded.conversations if c.state in ACTIVE_STATES
    )
    assert active and max(active.values()) == 1


def test_journal_replays_to_the_stored_state(db: Session, seeded: SeedResult) -> None:
    """RM5 : rejouer le journal d'une conversation redonne exactement son état final."""
    for conversation in seeded.conversations:
        state = None
        for row in conversation.events:
            if row.type == EventType.CONVERSATION_STATE_CHANGED:
                assert row.payload["from"] == (state.value if state else None)
                state = ConversationState(row.payload["to"])
            elif row.type != EventType.CONVERSATION_ESCALATED:
                state_machine.next_state(state, EventType(row.type))  # valide
        assert state is conversation.state, conversation.id


def test_journal_is_chronological_and_starts_with_session_started(
    seeded: SeedResult,
) -> None:
    for conversation in seeded.conversations:
        events = conversation.events
        assert events[0].type == EventType.SESSION_STARTED
        dates = [event.created_at for event in events]
        assert dates == sorted(dates)


def test_escalations_match_their_conversations(db: Session, seeded: SeedResult) -> None:
    escalations = db.scalars(select(Escalation)).all()

    assert {e.reason for e in escalations} == set(
        EscalationReason
    )  # les 3 motifs de RM1
    for escalation in escalations:
        conversation = escalation.conversation
        if conversation.state is S.EN_ATTENTE_AGENT:
            assert escalation.status is EscalationStatus.EN_ATTENTE
            assert escalation.agent_id is None
        elif conversation.state is S.EN_COURS_AGENT:
            assert escalation.status is EscalationStatus.AFFECTEE
            assert escalation.agent_id == conversation.agent_id
        else:
            assert escalation.status is EscalationStatus.RESOLUE
            assert escalation.resolved_at is not None


def test_queue_contains_a_waiting_escalation(db: Session, seeded: SeedResult) -> None:
    waiting = db.scalar(
        select(func.count())
        .select_from(Escalation)
        .where(Escalation.status == EscalationStatus.EN_ATTENTE)
    )
    assert waiting >= 1


def test_feedback_only_on_closed_conversations(seeded: SeedResult) -> None:
    rated = [c for c in seeded.conversations if c.satisfaction is not None]

    assert {c.satisfaction for c in rated} == {1, 2, 3, 4, 5}
    assert all(c.state is S.FERMEE for c in rated)


def test_messages_belong_to_the_conversation_timeline(
    db: Session, seeded: SeedResult
) -> None:
    for message in db.scalars(select(Message)):
        conversation = message.conversation
        assert (
            conversation.started_at
            <= message.created_at
            <= conversation.last_activity_at
        )


def test_events_have_an_author(db: Session, seeded: SeedResult) -> None:
    client_events = db.scalars(
        select(ConversationEvent).where(
            ConversationEvent.type == EventType.MESSAGE_RECEIVED
        )
    ).all()
    assert all(event.actor_id is not None for event in client_events)
    assert all(event.actor.role is UserRole.CLIENT for event in client_events)


def test_seed_is_valid_for_the_api(
    client: TestClient, db: Session, seeded: SeedResult
) -> None:
    """Les données de démo sont lisibles par l'API (schémas Pydantic)."""
    admin = next(u for u in seeded.users if u.role is UserRole.ADMIN)
    from tests.conftest import auth_headers

    headers = auth_headers(admin)
    conversations = client.get("/api/conversations?limit=200", headers=headers)
    assert conversations.status_code == 200
    assert len(conversations.json()) == db.scalar(
        select(func.count()).select_from(Conversation)
    )
    for path in ("/api/escalations", "/api/orders", "/api/agents"):
        assert client.get(path, headers=headers).status_code == 200, path


def test_schema_export_contains_every_table(db: Session) -> None:
    """L'export lit sqlite_master : on le vérifie sur la base de test."""
    from sqlalchemy import text

    connection = db.connection()
    connection.execute(text("CREATE TABLE alembic_version (version_num VARCHAR(32))"))
    connection.execute(text("INSERT INTO alembic_version VALUES ('test')"))

    schema = build_schema(connection)

    for table in ("users", "orders", "conversations", "messages", "escalations"):
        assert f"CREATE TABLE {table}" in schema
    assert "ix_conversations_one_active_per_client" in schema
    assert schema.index("CREATE TABLE users") < schema.index(
        "CREATE TABLE conversations"
    )
    assert "alembic_version (" not in schema


def test_users_table_unchanged_by_conversation_data(
    db: Session, seeded: SeedResult
) -> None:
    assert db.scalar(select(func.count()).select_from(User)) == len(seeded.users)

"""RM3 : expiration des conversations inactives, avec une horloge simulée (tâche 3.3)."""

import asyncio
from collections.abc import Callable
from datetime import timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.core.database import now
from app.domain.state_machine import ConversationState as S
from app.models import (
    Conversation,
    ConversationEvent,
    Escalation,
    EscalationReason,
    EscalationStatus,
    User,
    UserRole,
)
from app.services.session_watcher import expire_idle_conversations, run_session_watcher


def factory_for(db: Session) -> sessionmaker:
    return sessionmaker(bind=db.get_bind(), autoflush=False, expire_on_commit=False)


def make_conversation(
    db: Session, make_user: Callable[..., User], state: S, idle_minutes: int
) -> Conversation:
    conversation = Conversation(
        client_id=make_user(UserRole.CLIENT).id,  # une active par client (RM4)
        state=state,
        last_activity_at=now() - timedelta(minutes=idle_minutes),
    )
    db.add(conversation)
    db.commit()
    return conversation


@pytest.mark.parametrize(
    ("state", "expected"),
    [
        (S.NOUVELLE, S.ABANDONNEE),
        (S.EN_COURS_BOT, S.ABANDONNEE),
        (S.CLARIFICATION, S.ABANDONNEE),
        (S.EN_ATTENTE_AGENT, S.EN_ATTENTE_AGENT),  # reste en file (RM2)
        (S.RESOLUE, S.FERMEE),
        (S.EN_COURS_AGENT, S.EN_COURS_AGENT),  # un conseiller s'en occupe
    ],
)
def test_idle_conversation_expires_according_to_its_state(
    db: Session,
    make_user: Callable[..., User],
    live_bus: None,
    state: S,
    expected: S,
) -> None:
    conversation = make_conversation(db, make_user, state, idle_minutes=16)

    expired = asyncio.run(expire_idle_conversations(factory_for(db)))

    db.expire_all()
    assert conversation.state is expected
    assert expired == (0 if expected is state else 1)


def test_recent_conversation_is_kept_until_the_delay_has_passed(
    db: Session, make_user: Callable[..., User], live_bus: None
) -> None:
    conversation = make_conversation(db, make_user, S.EN_COURS_BOT, idle_minutes=10)
    factory = factory_for(db)

    assert asyncio.run(expire_idle_conversations(factory)) == 0
    later = now() + timedelta(minutes=6)
    assert asyncio.run(expire_idle_conversations(factory, at=later)) == 1
    db.expire_all()
    assert conversation.state is S.ABANDONNEE
    assert conversation.ended_at is not None


def test_timeout_is_journaled_once(
    db: Session, make_user: Callable[..., User], live_bus: None
) -> None:
    conversation = make_conversation(db, make_user, S.EN_COURS_BOT, idle_minutes=20)
    factory = factory_for(db)

    asyncio.run(expire_idle_conversations(factory))
    assert asyncio.run(expire_idle_conversations(factory)) == 0

    db.expire_all()
    assert conversation.state is S.ABANDONNEE
    events = db.scalars(select(ConversationEvent).order_by(ConversationEvent.id)).all()
    assert [event.type for event in events] == [
        "session.timeout",
        "conversation.state_changed",
    ]
    assert events[0].payload == {"inactive_minutes": 15}


def test_waiting_conversation_stays_in_the_queue(
    db: Session, make_user: Callable[..., User], live_bus: None
) -> None:
    """RM2 : sans message pendant des heures, la demande attend toujours un conseiller."""
    conversation = make_conversation(
        db, make_user, S.EN_ATTENTE_AGENT, idle_minutes=600
    )
    escalation = Escalation(
        conversation_id=conversation.id, reason=EscalationReason.REQUEST_HUMAN.value
    )
    db.add(escalation)
    db.commit()

    assert asyncio.run(expire_idle_conversations(factory_for(db))) == 0

    db.expire_all()
    assert conversation.state is S.EN_ATTENTE_AGENT
    assert escalation.status is EscalationStatus.EN_ATTENTE
    assert db.scalars(select(ConversationEvent)).all() == []


def test_watcher_survives_an_error(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = 0

    async def failing_then_stopping(_factory: object) -> int:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise RuntimeError("base indisponible")
        raise asyncio.CancelledError

    monkeypatch.setattr(
        "app.services.session_watcher.expire_idle_conversations", failing_then_stopping
    )

    with pytest.raises(asyncio.CancelledError):
        asyncio.run(run_session_watcher(lambda: None, interval=0))
    assert calls == 2

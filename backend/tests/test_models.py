"""Tests des modèles du domaine : valeurs par défaut, contraintes, RM4 en base, cascade et journal."""

from collections.abc import Callable
from decimal import Decimal

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.domain.state_machine import ConversationState
from app.events.types import ActorRole, Event, EventType
from app.models import (
    Conversation,
    ConversationEvent,
    Escalation,
    EscalationReason,
    EscalationStatus,
    Message,
    MessageSender,
    Order,
    OrderStatus,
    User,
    UserRole,
)

S = ConversationState


@pytest.fixture
def client_user(make_user: Callable[..., User]) -> User:
    return make_user(UserRole.CLIENT)


@pytest.fixture
def agent_user(make_user: Callable[..., User]) -> User:
    return make_user(UserRole.AGENT)


def add(db: Session, *objects: object) -> None:
    db.add_all(objects)
    db.commit()


# --- Order -----------------------------------------------------------------------


def test_order_defaults_and_relationship(db: Session, client_user: User) -> None:
    order = Order(id="CMD-10234", client_id=client_user.id, amount=Decimal("45000.00"))
    add(db, order)

    assert order.status is OrderStatus.EN_PREPARATION
    assert order.ordered_at.utcoffset() == settings.tz.utcoffset(order.ordered_at)
    assert order.delivered_at is None
    assert order.client.id == client_user.id
    assert db.get(Order, "CMD-10234").amount == Decimal("45000.00")


@pytest.mark.parametrize(
    "bad_id", ["CMD-123", "cmd-12345", "CMD-123456", "12345", "CMD-ABCDE"]
)
def test_order_id_must_follow_cmd_format(bad_id: str, client_user: User) -> None:
    with pytest.raises(ValueError, match="CMD-12345"):
        Order(id=bad_id, client_id=client_user.id, amount=Decimal(1000))


def test_order_amount_cannot_be_negative(db: Session, client_user: User) -> None:
    db.add(Order(id="CMD-00001", client_id=client_user.id, amount=Decimal(-1)))
    with pytest.raises(IntegrityError):
        db.commit()


def test_order_status_is_stored_as_lowercase_value(
    db: Session, client_user: User
) -> None:
    add(
        db,
        Order(
            id="CMD-00002",
            client_id=client_user.id,
            amount=1,
            status=OrderStatus.LIVREE,
        ),
    )

    stored = db.connection().exec_driver_sql("SELECT status FROM orders").scalar_one()
    assert stored == "livree"


# --- Conversation ----------------------------------------------------------------


def test_conversation_defaults(db: Session, client_user: User) -> None:
    conversation = Conversation(client_id=client_user.id)
    add(db, conversation)

    assert conversation.state is S.NOUVELLE
    assert conversation.fallback_count == 0
    assert conversation.agent_id is None
    assert conversation.satisfaction is None
    assert conversation.ended_at is None
    assert conversation.is_active
    assert conversation.client.id == client_user.id


@pytest.mark.parametrize(
    ("state", "active"),
    [
        (S.EN_COURS_AGENT, True),
        (S.RESOLUE, False),
        (S.FERMEE, False),
        (S.ABANDONNEE, False),
    ],
)
def test_conversation_is_active(state: ConversationState, active: bool) -> None:
    assert Conversation(state=state).is_active is active


def test_client_and_agent_relationships(
    db: Session, client_user: User, agent_user: User
) -> None:
    conversation = Conversation(
        client_id=client_user.id, agent_id=agent_user.id, state=S.EN_COURS_AGENT
    )
    add(db, conversation)

    assert conversation.client.role is UserRole.CLIENT
    assert conversation.agent.role is UserRole.AGENT


def test_rm4_only_one_active_conversation_per_client(
    db: Session, client_user: User
) -> None:
    add(db, Conversation(client_id=client_user.id, state=S.EN_COURS_BOT))

    db.add(Conversation(client_id=client_user.id))
    with pytest.raises(IntegrityError):
        db.commit()


def test_rm4_new_conversation_allowed_after_the_previous_one_ended(
    db: Session, client_user: User
) -> None:
    add(
        db,
        Conversation(client_id=client_user.id, state=S.FERMEE),
        Conversation(client_id=client_user.id, state=S.ABANDONNEE),
        Conversation(client_id=client_user.id, state=S.RESOLUE),
        Conversation(client_id=client_user.id, state=S.NOUVELLE),
    )

    query = select(Conversation).where(Conversation.client_id == client_user.id)
    assert len(db.scalars(query).all()) == 4


def test_rm4_is_per_client(db: Session, make_user: Callable[..., User]) -> None:
    first, second = make_user(), make_user()
    add(db, Conversation(client_id=first.id), Conversation(client_id=second.id))


@pytest.mark.parametrize("satisfaction", [0, 6])
def test_satisfaction_must_be_between_1_and_5(
    db: Session, client_user: User, satisfaction: int
) -> None:
    db.add(
        Conversation(
            client_id=client_user.id, state=S.FERMEE, satisfaction=satisfaction
        )
    )
    with pytest.raises(IntegrityError):
        db.commit()


def test_invalid_state_value_is_rejected_by_the_database(
    db: Session, client_user: User
) -> None:
    with pytest.raises(IntegrityError):
        db.connection().exec_driver_sql(
            "INSERT INTO conversations (client_id, state, fallback_count, started_at, "
            "last_activity_at) VALUES (?, 'INCONNU', 0, '2026-11-29', '2026-11-29')",
            (client_user.id,),
        )


# --- Message, Escalation ---------------------------------------------------------


def test_messages_are_ordered_and_keep_nlu_data(db: Session, client_user: User) -> None:
    conversation = Conversation(client_id=client_user.id)
    conversation.messages = [
        Message(
            sender=MessageSender.CLIENT,
            content="Où est ma commande ?",
            intent="ask_order_status",
            confidence=0.92,
        ),
        Message(
            sender=MessageSender.BOT, content="Quel est le numéro de votre commande ?"
        ),
    ]
    add(db, conversation)
    db.expire_all()

    reloaded = db.get(Conversation, conversation.id)
    assert [m.sender for m in reloaded.messages] == [
        MessageSender.CLIENT,
        MessageSender.BOT,
    ]
    assert reloaded.messages[0].intent == "ask_order_status"
    assert reloaded.messages[1].confidence is None


def test_message_confidence_must_be_between_0_and_1(
    db: Session, client_user: User
) -> None:
    conversation = Conversation(client_id=client_user.id)
    conversation.messages = [
        Message(sender=MessageSender.CLIENT, content="?", confidence=1.5)
    ]
    db.add(conversation)
    with pytest.raises(IntegrityError):
        db.commit()


def test_escalation_defaults_to_waiting(db: Session, client_user: User) -> None:
    conversation = Conversation(client_id=client_user.id, state=S.EN_ATTENTE_AGENT)
    escalation = Escalation(
        conversation=conversation, reason=EscalationReason.REQUEST_HUMAN
    )
    add(db, escalation)

    assert escalation.status is EscalationStatus.EN_ATTENTE
    assert escalation.reason == "request_human"
    assert escalation.agent_id is None
    assert escalation.assigned_at is None
    assert conversation.escalations == [escalation]


def test_deleting_an_agent_keeps_the_escalation(
    db: Session, client_user: User, agent_user: User
) -> None:
    conversation = Conversation(client_id=client_user.id, state=S.RESOLUE)
    escalation = Escalation(
        conversation=conversation,
        agent_id=agent_user.id,
        reason=EscalationReason.COMPLAIN,
        status=EscalationStatus.RESOLUE,
    )
    add(db, escalation)

    db.delete(agent_user)
    db.commit()
    db.expire_all()

    assert db.get(Escalation, escalation.id).agent_id is None


# --- Journal (ConversationEvent) -------------------------------------------------


def test_event_row_from_bus_event(db: Session, client_user: User) -> None:
    conversation = Conversation(client_id=client_user.id)
    add(db, conversation)
    event = Event(
        type=EventType.CONVERSATION_STATE_CHANGED,
        conversation_id=conversation.id,
        data={"from": "NOUVELLE", "to": "EN_COURS_BOT", "trigger": "message.received"},
    )

    row = ConversationEvent.from_event(event)
    add(db, row)
    db.expire_all()

    stored = db.get(ConversationEvent, row.id)
    assert stored.type == "conversation.state_changed"
    assert stored.actor_role is ActorRole.SYSTEM
    assert stored.actor_id is None
    assert stored.payload == {
        "from": "NOUVELLE",
        "to": "EN_COURS_BOT",
        "trigger": "message.received",
    }
    assert stored.created_at == event.ts  # date de l'événement, relue en GMT+3
    assert stored.conversation.events == [stored]


def test_event_row_keeps_its_author(db: Session, client_user: User) -> None:
    conversation = Conversation(client_id=client_user.id)
    add(db, conversation)

    row = ConversationEvent.from_event(
        Event(
            type=EventType.MESSAGE_RECEIVED,
            conversation_id=conversation.id,
            actor_role=ActorRole.CLIENT,
            actor_id=client_user.id,
            data={"message_id": 1, "content": "Bonjour"},
        )
    )
    add(db, row)

    assert row.actor.id == client_user.id


@pytest.mark.parametrize(
    "event",
    [
        Event(type=EventType.MESSAGE_RECEIVED),  # sans conversation
        Event(type=EventType.AGENT_AVAILABILITY_CHANGED, conversation_id=1),
    ],
)
def test_non_journaled_events_are_refused(event: Event) -> None:
    with pytest.raises(ValueError, match="pas journalisé"):
        ConversationEvent.from_event(event)


# --- Composition -----------------------------------------------------------------


def test_deleting_a_conversation_deletes_its_children(
    db: Session, client_user: User
) -> None:
    conversation = Conversation(client_id=client_user.id, state=S.EN_ATTENTE_AGENT)
    conversation.messages = [
        Message(sender=MessageSender.CLIENT, content="Je veux un humain")
    ]
    conversation.escalations = [Escalation(reason=EscalationReason.REQUEST_HUMAN)]
    conversation.events = [
        ConversationEvent(type="escalation.requested", actor_role=ActorRole.CLIENT)
    ]
    add(db, conversation)

    db.delete(conversation)
    db.commit()

    for model in (Message, Escalation, ConversationEvent):
        assert db.scalars(select(model)).all() == []

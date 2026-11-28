"""Statistiques du tableau de bord admin (tâche 3.2)."""

from collections.abc import Callable
from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.database import now
from app.domain.state_machine import ConversationState
from app.models import (
    Conversation,
    Escalation,
    EscalationReason,
    EscalationStatus,
    Message,
    MessageSender,
    Order,
    User,
    UserRole,
)
from tests.conftest import auth_headers


def get_stats(client: TestClient, admin: User, **params: int) -> dict:
    response = client.get(
        "/api/admin/stats", headers=auth_headers(admin), params=params
    )
    assert response.status_code == 200
    return response.json()


def test_stats_of_an_empty_database(
    client: TestClient, make_user: Callable[..., User]
) -> None:
    admin = make_user(UserRole.ADMIN)

    stats = get_stats(client, admin)

    assert stats["conversations"] == 0
    assert stats["escalation_rate"] == 0.0
    assert stats["average_satisfaction"] is None
    assert stats["average_wait_minutes"] is None
    assert stats["top_intents"] == []
    assert stats["agents"] == []
    assert stats["accounts"]["admins"] == 1
    assert len(stats["activity"]["series"]) == 7
    assert [item["count"] for item in stats["satisfaction_distribution"]] == [0] * 5


def test_stats_count_conversations_escalations_and_agents(
    client: TestClient, make_user: Callable[..., User], db: Session
) -> None:
    admin = make_user(UserRole.ADMIN)
    customer = make_user(UserRole.CLIENT)
    agent = make_user(UserRole.AGENT, is_available=True)
    escalated = Conversation(
        client_id=customer.id,
        agent_id=agent.id,
        state=ConversationState.FERMEE,
        satisfaction=4,
    )
    by_bot = Conversation(
        client_id=customer.id, state=ConversationState.FERMEE, satisfaction=5
    )
    old = Conversation(
        client_id=customer.id,
        state=ConversationState.ABANDONNEE,
        started_at=now() - timedelta(days=10),
    )
    active = Conversation(client_id=customer.id, state=ConversationState.EN_COURS_BOT)
    db.add_all([escalated, by_bot, old, active])
    db.flush()
    created = now()
    # Deux escalades de la même conversation : elle ne compte qu'une fois dans le taux.
    db.add_all(
        Escalation(
            conversation_id=escalated.id,
            agent_id=agent.id,
            reason=EscalationReason.COMPLAIN.value,
            status=EscalationStatus.RESOLUE,
            created_at=created,
            assigned_at=created + timedelta(minutes=10),
        )
        for _ in range(2)
    )
    for sender, intent in [
        (MessageSender.CLIENT, "ask_faq"),
        (MessageSender.CLIENT, "ask_faq"),
        (MessageSender.CLIENT, "greet"),
        (MessageSender.CLIENT, None),  # adressé à un conseiller : non analysé
        (MessageSender.BOT, None),
    ]:
        db.add(
            Message(conversation_id=active.id, sender=sender, content="…", intent=intent)
        )
    db.add(Order(id="CMD-00001", client_id=customer.id, amount=1000))
    db.commit()

    stats = get_stats(client, admin, days=7)

    assert stats["conversations"] == 4
    assert stats["active_conversations"] == 1
    assert stats["escalated_conversations"] == 1
    assert stats["escalation_rate"] == 0.25
    assert stats["resolved_conversations"] == 2
    assert stats["bot_resolved_conversations"] == 1
    assert stats["average_wait_minutes"] == 10
    assert stats["average_satisfaction"] == 4.5
    assert stats["ratings"] == 2
    assert stats["analyzed_messages"] == 3
    assert stats["top_intents"] == [
        {"key": "ask_faq", "count": 2},
        {"key": "greet", "count": 1},
    ]
    assert stats["escalation_reasons"] == [{"key": "complain", "count": 2}]
    assert stats["orders"] == [{"key": "en_preparation", "count": 1}]
    assert stats["live"] == {
        "waiting": 0,
        "unanswered": 0,
        "with_bot": 1,
        "with_agent": 0,
    }
    assert stats["accounts"] == {
        "clients": 1,
        "active_clients": 1,
        "agents": 1,
        "available_agents": 1,
        "admins": 1,
    }
    assert stats["agents"] == [
        {
            "id": agent.id,
            "name": agent.name,
            "is_available": True,
            "active": 0,
            "handled": 1,
            "resolved": 1,
            "average_satisfaction": 4.0,
        }
    ]
    today = stats["activity"]["series"][-1]
    assert today == {
        "date": now().date().isoformat(),
        "conversations": 3,
        "messages": 5,
        "escalations": 2,
    }
    # La conversation ouverte il y a 10 jours appartient à la période précédente.
    assert stats["activity"]["previous"]["conversations"] == 1


def test_the_queue_excludes_assigned_conversations(
    client: TestClient, make_user: Callable[..., User], db: Session
) -> None:
    admin = make_user(UserRole.ADMIN)
    agent = make_user(UserRole.AGENT)
    queued, unanswered, answered = [
        Conversation(client_id=make_user(UserRole.CLIENT).id, state=state)
        for state in (
            ConversationState.EN_ATTENTE_AGENT,
            ConversationState.EN_COURS_AGENT,  # affectée aussitôt (RM2)
            ConversationState.EN_COURS_AGENT,
        )
    ]
    unanswered.agent_id = answered.agent_id = agent.id
    db.add_all([queued, unanswered, answered])
    db.flush()
    db.add(
        Message(conversation_id=answered.id, sender=MessageSender.AGENT, content="…")
    )
    db.commit()

    assert get_stats(client, admin)["live"] == {
        "waiting": 1,
        "unanswered": 1,
        "with_bot": 0,
        "with_agent": 1,
    }


def test_stats_are_reserved_to_the_admin(
    client: TestClient, make_user: Callable[..., User]
) -> None:
    agent = make_user(UserRole.AGENT)

    assert client.get("/api/admin/stats").status_code == 401
    assert (
        client.get("/api/admin/stats", headers=auth_headers(agent)).status_code == 403
    )

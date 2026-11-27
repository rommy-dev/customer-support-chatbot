"""File des escalades, prise en charge par un agent et disponibilité des agents (RM2)."""

from typing import Literal

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.database import now
from app.domain.state_machine import ACTIVE_STATES, state_machine
from app.events import ActorRole, Event, EventType, event_bus
from app.models import Conversation, Escalation, EscalationStatus, User, UserRole
from app.services.errors import ConflictError, NotFoundError

AssignmentMode = Literal["auto", "manuel"]


def list_escalations(
    db: Session, *, status: EscalationStatus | None = None, agent_id: int | None = None
) -> list[Escalation]:
    """File d'attente : la plus ancienne escalade d'abord."""
    query = select(Escalation)
    if status is not None:
        query = query.where(Escalation.status == status)
    if agent_id is not None:
        query = query.where(Escalation.agent_id == agent_id)
    return list(db.scalars(query.order_by(Escalation.created_at, Escalation.id)))


def get_escalation(db: Session, escalation_id: int) -> Escalation:
    escalation = db.get(Escalation, escalation_id)
    if escalation is None:
        raise NotFoundError("Escalade introuvable")
    return escalation


def active_load(db: Session, agent_id: int) -> int:
    """Nombre de conversations actives traitées par l'agent (critère RM2)."""
    return db.scalar(
        select(func.count())
        .select_from(Conversation)
        .where(Conversation.agent_id == agent_id, Conversation.state.in_(ACTIVE_STATES))
    )


def list_agents(db: Session) -> list[tuple[User, int]]:
    agents = db.scalars(
        select(User).where(User.role == UserRole.AGENT).order_by(User.name)
    )
    return [(agent, active_load(db, agent.id)) for agent in agents]


async def assign(
    db: Session, escalation: Escalation, agent: User, *, mode: AssignmentMode
) -> Escalation:
    """Affecte l'escalade à l'agent et publie `agent.assigned`.

    `mode="manuel"` : l'agent prend en charge depuis la file ; `"auto"` : affectation RM2.
    """
    if agent.role is not UserRole.AGENT or not agent.is_active:
        raise ConflictError("Seul un agent actif peut prendre en charge une escalade")
    conversation = escalation.conversation
    state_machine.next_state(conversation.state, EventType.AGENT_ASSIGNED)

    # Mise à jour conditionnelle : si deux agents cliquent en même temps, un seul gagne.
    result = db.execute(
        update(Escalation)
        .where(
            Escalation.id == escalation.id,
            Escalation.status == EscalationStatus.EN_ATTENTE,
        )
        .values(agent_id=agent.id, status=EscalationStatus.AFFECTEE, assigned_at=now())
    )
    if result.rowcount == 0:
        db.rollback()
        raise ConflictError("Cette escalade est déjà prise en charge")
    conversation.agent_id = agent.id
    db.commit()
    db.refresh(escalation)

    await event_bus.publish(
        Event(
            type=EventType.AGENT_ASSIGNED,
            conversation_id=conversation.id,
            actor_role=ActorRole.AGENT if mode == "manuel" else ActorRole.SYSTEM,
            actor_id=agent.id if mode == "manuel" else None,
            data={"escalation_id": escalation.id, "agent_id": agent.id, "mode": mode},
        )
    )
    return escalation


async def set_availability(db: Session, agent: User, is_available: bool) -> User:
    """Change la disponibilité ; l'abonné d'affectation (2.7) traite alors la file d'attente."""
    agent.is_available = is_available
    db.commit()
    db.refresh(agent)

    await event_bus.publish(
        Event(
            type=EventType.AGENT_AVAILABILITY_CHANGED,
            actor_role=ActorRole.AGENT,
            actor_id=agent.id,
            data={"agent_id": agent.id, "is_available": is_available},
        )
    )
    return agent

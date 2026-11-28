"""Ouverture, reprise, consultation et clôture des conversations.

Les services valident l'action avec la machine à états puis **publient** l'événement ;
le changement d'état lui-même est appliqué par l'abonné « machine à états » (tâche 2.7).
"""

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import now
from app.domain.state_machine import (
    ACTIVE_STATES,
    CLIENT_CLOSABLE_STATES,
    ConversationState,
    state_machine,
)
from app.events import ActorRole, Event, EventType
from app.models import Conversation, EscalationStatus, User, UserRole
from app.services.errors import ConflictError, ForbiddenError, NotFoundError
from app.services.publishing import publish_event


def actor_role(user: User | None) -> ActorRole:
    """Auteur d'un événement : le rôle de l'utilisateur, ou `system` pour le bot."""
    return ActorRole(user.role.value) if user is not None else ActorRole.SYSTEM


def get_active_for_client(db: Session, client_id: int) -> Conversation | None:
    return db.scalar(
        select(Conversation).where(
            Conversation.client_id == client_id,
            Conversation.state.in_(ACTIVE_STATES),
        )
    )


async def open_or_resume(db: Session, client: User) -> tuple[Conversation, bool]:
    """RM4 : renvoie la conversation active du client, ou en ouvre une nouvelle.

    Le booléen vaut vrai si la conversation vient d'être créée.
    """
    existing = get_active_for_client(db, client.id)
    if existing is not None:
        return existing, False

    conversation = Conversation(client_id=client.id)
    db.add(conversation)
    try:
        db.commit()
    except IntegrityError:
        # Deux ouvertures simultanées : l'index partiel RM4 a refusé la seconde.
        db.rollback()
        existing = get_active_for_client(db, client.id)
        if existing is None:
            raise
        return existing, False

    db.refresh(conversation)
    await publish_event(
        db,
        Event(
            type=EventType.SESSION_STARTED,
            conversation_id=conversation.id,
            actor_role=ActorRole.CLIENT,
            actor_id=client.id,
            data={"client_id": client.id},
        ),
    )
    return conversation, True


def can_view(user: User, conversation: Conversation) -> bool:
    """Client : ses conversations. Agent : celles qui lui sont affectées ou en file d'attente."""
    if user.role is UserRole.ADMIN:
        return True
    if user.role is UserRole.CLIENT:
        return conversation.client_id == user.id
    return conversation.agent_id == user.id or any(
        escalation.status is EscalationStatus.EN_ATTENTE
        for escalation in conversation.escalations
    )


def get_for_user(db: Session, conversation_id: int, user: User) -> Conversation:
    conversation = db.get(Conversation, conversation_id)
    if conversation is None:
        raise NotFoundError("Conversation introuvable")
    if not can_view(user, conversation):
        raise ForbiddenError("Vous n'avez pas accès à cette conversation")
    return conversation


def list_for_user(
    db: Session,
    user: User,
    *,
    state: ConversationState | None = None,
    client_id: int | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[Conversation]:
    """Les plus récemment actives d'abord. Le filtre `client_id` n'a d'effet que pour l'admin."""
    query = select(Conversation)
    if user.role is UserRole.CLIENT:
        query = query.where(Conversation.client_id == user.id)
    elif user.role is UserRole.AGENT:
        query = query.where(Conversation.agent_id == user.id)
    elif client_id is not None:
        query = query.where(Conversation.client_id == client_id)
    if state is not None:
        query = query.where(Conversation.state == state)
    query = query.order_by(Conversation.last_activity_at.desc(), Conversation.id.desc())
    return list(db.scalars(query.limit(limit).offset(offset)))


async def close(
    db: Session, conversation: Conversation, *, actor: User | None = None
) -> None:
    """Clôture par l'agent affecté, un admin, le bot (« au revoir », `actor` None) ou le client.

    Le client ne peut terminer que tant que seul l'assistant lui répond
    (CLIENT_CLOSABLE_STATES) : avec un conseiller, c'est le conseiller qui clôture.
    """
    if (
        actor is not None
        and actor.role is UserRole.AGENT
        and conversation.agent_id != actor.id
    ):
        raise ForbiddenError("Seul l'agent affecté peut clôturer cette conversation")
    if actor is not None and actor.role is UserRole.CLIENT:
        if conversation.client_id != actor.id:
            raise ForbiddenError("Ce n'est pas votre conversation")
        if conversation.state not in CLIENT_CLOSABLE_STATES:
            raise ConflictError(
                "Un conseiller s'occupe de votre demande : il clôturera la conversation"
            )
    state_machine.next_state(conversation.state, EventType.CONVERSATION_CLOSED)

    for escalation in conversation.escalations:
        if escalation.status is not EscalationStatus.RESOLUE:
            escalation.status = EscalationStatus.RESOLUE
            escalation.resolved_at = now()
    conversation.last_activity_at = now()
    db.commit()

    await publish_event(
        db,
        Event(
            type=EventType.CONVERSATION_CLOSED,
            conversation_id=conversation.id,
            actor_role=actor_role(actor),
            actor_id=actor.id if actor is not None else None,
            data={"closed_by": actor.role.value if actor is not None else "bot"},
        ),
    )


async def submit_feedback(
    db: Session, conversation: Conversation, client: User, satisfaction: int
) -> None:
    """Évaluation de 1 à 5 par le client, une seule fois, après résolution."""
    if conversation.client_id != client.id:
        raise ForbiddenError("Seul le client de la conversation peut l'évaluer")
    if conversation.satisfaction is not None:
        raise ConflictError("Cette conversation a déjà été évaluée")
    state_machine.next_state(conversation.state, EventType.FEEDBACK_SUBMITTED)

    conversation.satisfaction = satisfaction
    db.commit()

    await publish_event(
        db,
        Event(
            type=EventType.FEEDBACK_SUBMITTED,
            conversation_id=conversation.id,
            actor_role=ActorRole.CLIENT,
            actor_id=client.id,
            data={"satisfaction": satisfaction},
        ),
    )

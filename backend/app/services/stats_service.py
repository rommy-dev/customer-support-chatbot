"""Statistiques du tableau de bord admin, calculées à la demande à partir de la base."""

from datetime import datetime, time, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import now
from app.domain.state_machine import ACTIVE_STATES, ConversationState
from app.models import (
    Conversation,
    Escalation,
    EscalationStatus,
    Message,
    MessageSender,
    Order,
    User,
    UserRole,
)
from app.schemas.admin import (
    AccountsRead,
    ActivityRead,
    AgentStats,
    CountItem,
    DailyActivity,
    LiveRead,
    PeriodTotals,
    StatsRead,
)

TOP_INTENTS = 6
S = ConversationState
RESOLVED_STATES = (S.RESOLUE, S.FERMEE)

# Colonne datée de chaque série d'activité.
ACTIVITY_COLUMNS = {
    "conversations": Conversation.started_at,
    "messages": Message.created_at,
    "escalations": Escalation.created_at,
}


def compute_stats(db: Session, days: int = 7) -> StatsRead:
    states = _count_by(db, Conversation.state)
    by_state = {item.key: item.count for item in states}
    total = sum(by_state.values())
    # Une conversation escaladée deux fois ne compte qu'une fois.
    escalated = db.scalar(select(func.count(Escalation.conversation_id.distinct()))) or 0
    resolved = sum(by_state.get(state, 0) for state in RESOLVED_STATES)
    bot_resolved = db.scalar(
        select(func.count(Conversation.id)).where(
            Conversation.state.in_(RESOLVED_STATES), ~Conversation.escalations.any()
        )
    )
    average, ratings = db.execute(
        select(
            func.avg(Conversation.satisfaction), func.count(Conversation.satisfaction)
        )
    ).one()
    notes = {
        item.key: item.count
        for item in _count_by(
            db, Conversation.satisfaction, Conversation.satisfaction.is_not(None)
        )
    }

    return StatsRead(
        conversations=total,
        active_conversations=sum(by_state.get(state, 0) for state in ACTIVE_STATES),
        escalated_conversations=escalated,
        escalation_rate=escalated / total if total else 0.0,
        resolved_conversations=resolved,
        bot_resolved_conversations=bot_resolved or 0,
        average_wait_minutes=_average_wait_minutes(db),
        average_satisfaction=average,
        ratings=ratings,
        satisfaction_distribution=[
            CountItem(key=str(note), count=notes.get(str(note), 0))
            for note in range(1, 6)
        ],
        analyzed_messages=db.scalar(select(func.count(Message.id)).where(*_analyzed()))
        or 0,
        top_intents=_count_by(db, Message.intent, *_analyzed(), limit=TOP_INTENTS),
        escalation_reasons=_count_by(db, Escalation.reason),
        states=states,
        orders=_count_by(db, Order.status),
        live=_live(db, by_state),
        accounts=_accounts(db),
        agents=_agents(db),
        activity=_activity(db, days),
    )


def _analyzed() -> tuple:
    """Messages du client analysés par Rasa (pas ceux adressés à un conseiller)."""
    return (Message.sender == MessageSender.CLIENT, Message.intent.is_not(None))


def _count_by(db: Session, column, *filters, limit: int | None = None) -> list[CountItem]:
    """Effectif par valeur, la plus fréquente d'abord (puis par ordre alphabétique)."""
    count = func.count()
    query = (
        select(column, count)
        .where(*filters)
        .group_by(column)
        .order_by(count.desc(), column)
        .limit(limit)
    )
    return [CountItem(key=str(key), count=number) for key, number in db.execute(query)]


def _average_wait_minutes(db: Session) -> float | None:
    waits = [
        (assigned - created).total_seconds() / 60
        for created, assigned in db.execute(
            select(Escalation.created_at, Escalation.assigned_at).where(
                Escalation.assigned_at.is_not(None)
            )
        )
    ]
    return sum(waits) / len(waits) if waits else None


def _live(db: Session, by_state: dict[str, int]) -> LiveRead:
    """RM2 : une conversation affectée sort de la file, même sans réponse du conseiller."""
    assigned = by_state.get(S.EN_COURS_AGENT, 0)
    unanswered = (
        db.scalar(
            select(func.count(Conversation.id)).where(
                Conversation.state == S.EN_COURS_AGENT,
                ~Conversation.messages.any(Message.sender == MessageSender.AGENT),
            )
        )
        or 0
    )
    return LiveRead(
        waiting=by_state.get(S.EN_ATTENTE_AGENT, 0),
        unanswered=unanswered,
        with_bot=sum(
            by_state.get(state, 0)
            for state in (S.NOUVELLE, S.EN_COURS_BOT, S.CLARIFICATION)
        ),
        with_agent=assigned - unanswered,
    )


def _accounts(db: Session) -> AccountsRead:
    users = db.execute(select(User.role, User.is_active, User.is_available)).all()
    clients = [user for user in users if user.role is UserRole.CLIENT]
    agents = [user for user in users if user.role is UserRole.AGENT and user.is_active]
    return AccountsRead(
        clients=len(clients),
        active_clients=sum(user.is_active for user in clients),
        agents=len(agents),
        available_agents=sum(user.is_available for user in agents),
        admins=sum(user.role is UserRole.ADMIN for user in users),
    )


def _agents(db: Session) -> list[AgentStats]:
    """Charge et résultats de chaque agent actif, le plus sollicité d'abord."""

    def per_agent(column, value, *filters) -> dict:
        query = select(column, value).where(column.is_not(None), *filters)
        return dict(db.execute(query.group_by(column)).all())

    handled_count = func.count(Escalation.conversation_id.distinct())
    active = per_agent(
        Conversation.agent_id,
        func.count(),
        Conversation.state == S.EN_COURS_AGENT,
    )
    handled = per_agent(Escalation.agent_id, handled_count)
    resolved = per_agent(
        Escalation.agent_id,
        handled_count,
        Escalation.status == EscalationStatus.RESOLUE,
    )
    satisfaction = per_agent(Conversation.agent_id, func.avg(Conversation.satisfaction))

    agents = db.scalars(
        select(User)
        .where(User.role == UserRole.AGENT, User.is_active)
        .order_by(User.name)
    )
    rows = [
        AgentStats(
            id=agent.id,
            name=agent.name,
            is_available=agent.is_available,
            active=active.get(agent.id, 0),
            handled=handled.get(agent.id, 0),
            resolved=resolved.get(agent.id, 0),
            average_satisfaction=satisfaction.get(agent.id),
        )
        for agent in agents
    ]
    return sorted(rows, key=lambda row: -row.handled)


def _activity(db: Session, days: int) -> ActivityRead:
    today = now()
    first_day = today.date() - timedelta(days=days - 1)
    start = datetime.combine(first_day, time.min, tzinfo=today.tzinfo)
    previous_start = start - timedelta(days=days)

    per_day: dict[str, dict[str, int]] = {}
    previous: dict[str, int] = {}
    for name, column in ACTIVITY_COLUMNS.items():
        day = func.date(column)  # dates stockées en heure locale (TZDateTime)
        query = select(day, func.count()).where(column >= start).group_by(day)
        per_day[name] = dict(db.execute(query).all())
        previous[name] = (
            db.scalar(
                select(func.count()).where(column >= previous_start, column < start)
            )
            or 0
        )

    dates = [first_day + timedelta(days=offset) for offset in range(days)]
    return ActivityRead(
        days=days,
        series=[
            DailyActivity(
                date=date,
                **{
                    name: counts.get(date.isoformat(), 0)
                    for name, counts in per_day.items()
                },
            )
            for date in dates
        ],
        previous=PeriodTotals(**previous),
    )

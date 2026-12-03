"""Schémas Pydantic des routes réservées à l'administrateur."""

from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict

from app.events.types import ActorRole
from app.models.user import UserRole
from app.schemas.auth import RegisterRequest
from app.schemas.user import UserRead, UserSummary


class AdminUserCreate(RegisterRequest):
    """Création d'un compte par un admin : contrairement à l'inscription, le rôle est libre."""

    role: UserRole
    is_available: bool = False


class UserActiveUpdate(BaseModel):
    is_active: bool


class AdminUserRead(UserRead):
    """Compte vu par l'admin, avec la raison qui empêche de le désactiver."""

    deactivation_blocked: str | None


class ConversationEventRead(BaseModel):
    """Une ligne du journal des conversations (RM5)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    conversation_id: int
    type: str
    actor_role: ActorRole
    # `null` pour le système, ou si le compte a été supprimé.
    actor: UserSummary | None
    payload: dict[str, Any]
    created_at: datetime


class CountItem(BaseModel):
    """Effectif d'une valeur (intention, motif, état, note…)."""

    key: str
    count: int


class DailyActivity(BaseModel):
    date: date
    conversations: int
    messages: int
    escalations: int


class PeriodTotals(BaseModel):
    conversations: int
    messages: int
    escalations: int


class ActivityRead(BaseModel):
    """Activité jour par jour sur la période demandée, aujourd'hui compris."""

    days: int
    series: list[DailyActivity]
    # Totaux de la période de même durée qui précède (comparaison).
    previous: PeriodTotals


class LiveRead(BaseModel):
    """Conversations actives, selon qui s'occupe du client."""

    # En file : escaladée, aucun conseiller affecté.
    waiting: int
    # Conseiller affecté qui n'a encore rien écrit.
    unanswered: int
    with_bot: int
    # Un conseiller a déjà répondu.
    with_agent: int


class AccountsRead(BaseModel):
    clients: int
    active_clients: int
    agents: int
    available_agents: int
    admins: int


class AgentStats(BaseModel):
    id: int
    name: str
    is_available: bool
    active: int
    handled: int
    resolved: int
    average_satisfaction: float | None


class StatsRead(BaseModel):
    """Chiffres du tableau de bord admin ; seule `activity` dépend de la période."""

    conversations: int
    active_conversations: int
    escalated_conversations: int
    # Part des conversations transmises au moins une fois à un conseiller (0 à 1).
    escalation_rate: float
    # Conversations résolues, et parmi elles celles réglées sans conseiller.
    resolved_conversations: int
    bot_resolved_conversations: int
    # Délai moyen entre l'escalade et l'affectation d'un conseiller (RM2).
    average_wait_minutes: float | None
    average_satisfaction: float | None
    ratings: int
    satisfaction_distribution: list[CountItem]
    analyzed_messages: int
    top_intents: list[CountItem]
    escalation_reasons: list[CountItem]
    states: list[CountItem]
    orders: list[CountItem]
    live: LiveRead
    accounts: AccountsRead
    agents: list[AgentStats]
    activity: ActivityRead

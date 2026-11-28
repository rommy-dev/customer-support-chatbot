"""Routes des escalades : file d'attente et prise en charge manuelle par un agent."""

from fastapi import APIRouter

from app.api.deps import AgentUser, DbSession, StaffUser
from app.models import Escalation, EscalationStatus
from app.schemas.escalation import EscalationRead
from app.services import escalation_service

router = APIRouter(prefix="/escalations", tags=["escalations"])


@router.get("", response_model=list[EscalationRead])
def list_escalations(
    db: DbSession,
    _staff: StaffUser,
    status: EscalationStatus | None = None,
    agent_id: int | None = None,
) -> list[Escalation]:
    """File des escalades, la plus ancienne d'abord (`?status=en_attente` pour la file)."""
    return escalation_service.list_escalations(db, status=status, agent_id=agent_id)


@router.get("/{escalation_id}", response_model=EscalationRead)
def get_escalation(escalation_id: int, db: DbSession, _staff: StaffUser) -> Escalation:
    return escalation_service.get_escalation(db, escalation_id)


@router.post("/{escalation_id}/take", response_model=EscalationRead)
async def take_escalation(
    escalation_id: int, db: DbSession, agent: AgentUser
) -> Escalation:
    """L'agent connecté prend en charge l'escalade (409 si un autre l'a déjà prise)."""
    escalation = escalation_service.get_escalation(db, escalation_id)
    return await escalation_service.assign(db, escalation, agent, mode="manuel")

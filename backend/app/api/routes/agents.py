"""Routes des agents : disponibilité (agent) et liste avec charge de travail (admin)."""

from fastapi import APIRouter

from app.api.deps import AdminUser, AgentUser, DbSession
from app.models import User
from app.schemas.escalation import AgentRead, AvailabilityUpdate
from app.schemas.user import UserRead
from app.services import escalation_service

router = APIRouter(prefix="/agents", tags=["agents"])


@router.get("", response_model=list[AgentRead])
def list_agents(db: DbSession, _admin: AdminUser) -> list[AgentRead]:
    return [
        AgentRead(
            **UserRead.model_validate(agent).model_dump(), active_conversations=load
        )
        for agent, load in escalation_service.list_agents(db)
    ]


@router.patch("/me/availability", response_model=UserRead)
async def update_my_availability(
    data: AvailabilityUpdate, db: DbSession, agent: AgentUser
) -> User:
    return await escalation_service.set_availability(db, agent, data.is_available)

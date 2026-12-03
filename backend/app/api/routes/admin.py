"""Routes réservées à l'administrateur."""

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import AdminUser, DbSession
from app.models import ConversationEvent
from app.models.user import User, UserRole
from app.schemas.admin import (
    AdminUserCreate,
    AdminUserRead,
    ConversationEventRead,
    StatsRead,
    UserActiveUpdate,
)
from app.schemas.escalation import AvailabilityUpdate
from app.schemas.user import UserRead
from app.services import (
    conversation_service,
    escalation_service,
    stats_service,
    user_service,
)
from app.services.errors import ConflictError
from app.services.user_service import EmailAlreadyUsedError, create_user

router = APIRouter(prefix="/admin", tags=["admin"])


@router.post("/users", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def create_account(data: AdminUserCreate, db: DbSession, _admin: AdminUser) -> User:
    """Crée un compte client, agent ou admin (seul moyen de créer un agent ou un admin)."""
    try:
        return create_user(
            db,
            name=data.name,
            email=data.email,
            password=data.password,
            role=data.role,
            is_available=data.is_available,
        )
    except EmailAlreadyUsedError:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Cet email est déjà utilisé"
        ) from None


@router.get("/users", response_model=list[AdminUserRead])
def list_accounts(db: DbSession, admin: AdminUser) -> list[AdminUserRead]:
    return [
        AdminUserRead(
            **UserRead.model_validate(user).model_dump(),
            deactivation_blocked=user_service.deactivation_blocker(
                db, user, actor=admin
            ),
        )
        for user in user_service.list_users(db)
    ]


@router.patch("/users/{user_id}/availability", response_model=UserRead)
async def update_agent_availability(
    user_id: int, data: AvailabilityUpdate, db: DbSession, admin: AdminUser
) -> User:
    """Rend un conseiller actif disponible ou non (RM2 : la file est alors traitée)."""
    user = user_service.get_user(db, user_id)
    if user.role is not UserRole.AGENT or not user.is_active:
        raise ConflictError("Seul un conseiller au compte actif a une disponibilité")
    return await escalation_service.set_availability(
        db, user, data.is_available, actor=admin
    )


@router.patch("/users/{user_id}", response_model=UserRead)
def update_account(
    user_id: int, data: UserActiveUpdate, db: DbSession, admin: AdminUser
) -> User:
    """Désactive (plus de connexion) ou réactive un compte."""
    return user_service.set_active(db, user_id, data.is_active, actor=admin)


@router.get(
    "/conversations/{conversation_id}/events",
    response_model=list[ConversationEventRead],
)
def list_conversation_events(
    conversation_id: int, db: DbSession, admin: AdminUser
) -> list[ConversationEvent]:
    """RM5 : journal d'une conversation, dans l'ordre d'écriture."""
    return conversation_service.get_for_user(db, conversation_id, admin).events


@router.get("/stats", response_model=StatsRead)
def get_stats(
    db: DbSession,
    _admin: AdminUser,
    days: int = Query(7, ge=1, le=90, description="Période de l'activité, en jours"),
) -> StatsRead:
    """Tableau de bord : activité, escalades, équipe, comptes et satisfaction."""
    return stats_service.compute_stats(db, days)

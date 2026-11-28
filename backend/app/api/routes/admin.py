"""Routes réservées à l'administrateur."""

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import AdminUser, DbSession
from app.models import ConversationEvent
from app.models.user import User
from app.schemas.admin import AdminUserCreate, ConversationEventRead, StatsRead
from app.schemas.user import UserRead
from app.services import conversation_service, stats_service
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

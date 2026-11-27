"""Routes des conversations : ouverture/reprise (RM4), historique, messages, clôture, évaluation."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status

from app.api.deps import ClientUser, CurrentUser, DbSession
from app.domain.state_machine import ConversationState
from app.models import Conversation, Message, UserRole
from app.schemas.conversation import (
    ConversationDetail,
    ConversationRead,
    FeedbackCreate,
    MessageCreate,
    MessageRead,
)
from app.services import conversation_service, message_service
from app.services.errors import ForbiddenError
from app.services.rasa_client import RasaClient, get_rasa_client

router = APIRouter(prefix="/conversations", tags=["conversations"])

Rasa = Annotated[RasaClient, Depends(get_rasa_client)]


@router.post(
    "",
    response_model=ConversationDetail,
    status_code=status.HTTP_201_CREATED,
    responses={200: {"description": "Conversation active existante (RM4)"}},
)
async def open_conversation(
    db: DbSession, client: ClientUser, rasa: Rasa, response: Response
) -> Conversation:
    """Ouvre une conversation avec l'accueil du bot, ou renvoie la conversation active (200)."""
    conversation, created = await conversation_service.open_or_resume(db, client)
    if created:
        await message_service.send_greeting(db, conversation, rasa)
        db.refresh(conversation)
    else:
        response.status_code = status.HTTP_200_OK
    return conversation


@router.get("/active", response_model=ConversationDetail | None)
def get_active_conversation(db: DbSession, client: ClientUser) -> Conversation | None:
    """Conversation active du client connecté, ou `null` s'il n'en a pas."""
    return conversation_service.get_active_for_client(db, client.id)


@router.get("", response_model=list[ConversationRead])
def list_conversations(
    db: DbSession,
    user: CurrentUser,
    state: ConversationState | None = None,
    client_id: int | None = Query(None, description="Filtre réservé à l'admin"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> list[Conversation]:
    """Client : ses conversations. Agent : celles qui lui sont affectées. Admin : toutes."""
    return conversation_service.list_for_user(
        db, user, state=state, client_id=client_id, limit=limit, offset=offset
    )


@router.get("/{conversation_id}", response_model=ConversationDetail)
def get_conversation(
    conversation_id: int, db: DbSession, user: CurrentUser
) -> Conversation:
    return conversation_service.get_for_user(db, conversation_id, user)


@router.get("/{conversation_id}/messages", response_model=list[MessageRead])
def list_messages(
    conversation_id: int, db: DbSession, user: CurrentUser
) -> list[Message]:
    return conversation_service.get_for_user(db, conversation_id, user).messages


@router.post(
    "/{conversation_id}/messages",
    response_model=list[MessageRead],
    status_code=status.HTTP_201_CREATED,
)
async def post_message(
    conversation_id: int,
    data: MessageCreate,
    db: DbSession,
    user: CurrentUser,
    rasa: Rasa,
) -> list[Message]:
    """Message du client (suivi des réponses du bot) ou réponse de l'agent affecté."""
    conversation = conversation_service.get_for_user(db, conversation_id, user)
    if user.role is UserRole.CLIENT:
        return await message_service.handle_client_message(
            db, conversation, user, data.content, rasa
        )
    if user.role is UserRole.AGENT:
        return [
            await message_service.post_agent_message(
                db, conversation, user, data.content
            )
        ]
    raise ForbiddenError("Un administrateur ne participe pas aux conversations")


@router.post("/{conversation_id}/close", response_model=ConversationRead)
async def close_conversation(
    conversation_id: int, db: DbSession, user: CurrentUser
) -> Conversation:
    """Clôture : agent affecté ou admin ; le client, tant que seul l'assistant répond."""
    conversation = conversation_service.get_for_user(db, conversation_id, user)
    await conversation_service.close(db, conversation, actor=user)
    return conversation


@router.post("/{conversation_id}/feedback", response_model=ConversationRead)
async def submit_feedback(
    conversation_id: int, data: FeedbackCreate, db: DbSession, client: ClientUser
) -> Conversation:
    conversation = conversation_service.get_for_user(db, conversation_id, client)
    await conversation_service.submit_feedback(
        db, conversation, client, data.satisfaction
    )
    return conversation

"""Endpoint WebSocket authentifié : `GET /ws?token=<JWT>`.

À la connexion, le rôle du jeton détermine les salles rejointes automatiquement :
- client : la salle de sa conversation active ;
- agent : `role:agent` et les salles de ses conversations actives ;
- admin : `role:admin`.

Messages acceptés du navigateur (enveloppe `{type, conversation_id, data}`) :
- `message.send` `{content}` : passe par le même pipeline que la route REST ;
- `typing.start` / `typing.stop` : relayés aux autres membres de la salle, non journalisés ;
- `conversation.join` / `conversation.leave` : suivre une conversation (agent, admin) ;
- `ping` : répond `pong` (maintien de la connexion).

Les réponses (messages, changements d'état…) arrivent par l'abonné WebSocket du bus.
"""

import json
import logging
from collections.abc import Callable
from typing import Annotated, Any

import jwt
from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_session_factory
from app.core.security import decode_access_token
from app.domain.state_machine import ACTIVE_STATES, InvalidTransition
from app.models import Conversation, User, UserRole
from app.schemas.conversation import MessageCreate
from app.services import conversation_service, message_service
from app.services.errors import ForbiddenError, ServiceError
from app.services.rasa_client import RasaClient, get_rasa_client
from app.ws.manager import Peer, conversation_room, envelope, manager

logger = logging.getLogger(__name__)

router = APIRouter(tags=["websocket"])

# Code de fermeture applicatif : jeton absent, invalide ou expiré.
CLOSE_UNAUTHORIZED = 4401

TYPING_TYPES = {"typing.start", "typing.stop"}


class ClientRequestError(Exception):
    """Requête du navigateur refusée ; renvoyée sous forme d'enveloppe `error`."""


def authenticate(
    token: str | None, session_factory: Callable[[], Session]
) -> User | None:
    if not token:
        return None
    try:
        user_id = int(decode_access_token(token)["sub"])
    except (jwt.InvalidTokenError, ValueError, KeyError):
        return None
    with session_factory() as db:
        user = db.get(User, user_id)
        return user if user is not None and user.is_active else None


def initial_rooms(db: Session, user: User) -> list[int]:
    """Conversations actives à suivre dès la connexion."""
    if user.role is UserRole.CLIENT:
        column = Conversation.client_id
    elif user.role is UserRole.AGENT:
        column = Conversation.agent_id
    else:
        return []
    return list(
        db.scalars(
            select(Conversation.id).where(
                column == user.id, Conversation.state.in_(ACTIVE_STATES)
            )
        )
    )


@router.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    session_factory: Annotated[Callable[[], Session], Depends(get_session_factory)],
    rasa: Annotated[RasaClient, Depends(get_rasa_client)],
    token: Annotated[str | None, Query()] = None,
) -> None:
    user = authenticate(token, session_factory)
    if user is None:
        await websocket.close(
            code=CLOSE_UNAUTHORIZED, reason="Jeton invalide ou expiré"
        )
        return

    peer = Peer(user_id=user.id, role=user.role, name=user.name)
    await manager.connect(websocket, peer)
    with session_factory() as db:
        for conversation_id in initial_rooms(db, user):
            manager.join(websocket, conversation_room(conversation_id))
    await manager.send(
        websocket,
        envelope(
            "connection.ready",
            data={
                "user": {
                    "id": peer.user_id,
                    "name": peer.name,
                    "role": peer.role.value,
                },
                "rooms": sorted(manager.rooms_of(websocket)),
            },
        ),
    )

    try:
        while True:
            raw = await websocket.receive_text()
            await _dispatch(websocket, peer, raw, session_factory, rasa)
    except WebSocketDisconnect:
        pass
    finally:
        manager.disconnect(websocket)


async def _dispatch(
    websocket: WebSocket,
    peer: Peer,
    raw: str,
    session_factory: Callable[[], Session],
    rasa: RasaClient,
) -> None:
    """Traite un message du navigateur ; toute erreur devient une enveloppe `error`."""
    request: dict[str, Any] = {}
    try:
        request = json.loads(raw)
        if not isinstance(request, dict) or not isinstance(request.get("type"), str):
            raise ClientRequestError(
                "Message invalide : un objet JSON avec « type » est attendu"
            )
        await _handle(websocket, peer, request, session_factory, rasa)
    except (json.JSONDecodeError, ClientRequestError) as error:
        await _error(
            websocket,
            request,
            str(error) if isinstance(error, ClientRequestError) else "JSON invalide",
        )
    except ServiceError as error:
        await _error(websocket, request, error.message)
    except InvalidTransition as error:
        await _error(
            websocket,
            request,
            "Action impossible dans l'état actuel de la conversation",
            state=error.state.value if error.state else None,
            event=error.event_type.value,
        )
    except ValidationError as error:
        await _error(websocket, request, error.errors()[0]["msg"])


async def _handle(
    websocket: WebSocket,
    peer: Peer,
    request: dict[str, Any],
    session_factory: Callable[[], Session],
    rasa: RasaClient,
) -> None:
    type_ = request["type"]
    if type_ == "ping":
        await manager.send(websocket, envelope("pong"))
        return

    conversation_id = request.get("conversation_id")
    if not isinstance(conversation_id, int):
        raise ClientRequestError("« conversation_id » (entier) est obligatoire")
    room = conversation_room(conversation_id)
    data = request.get("data") or {}

    if type_ in TYPING_TYPES:
        if not manager.is_in(websocket, room):
            raise ForbiddenError("Rejoignez d'abord cette conversation")
        await manager.broadcast(
            [room],
            envelope(
                type_,
                conversation_id,
                {"user_id": peer.user_id, "name": peer.name, "role": peer.role.value},
            ),
            exclude=websocket,
        )
        return

    if type_ == "conversation.leave":
        manager.leave(websocket, room)
        await manager.send(websocket, envelope("conversation.left", conversation_id))
        return

    with session_factory() as db:
        user = db.get(User, peer.user_id)
        if user is None or not user.is_active:
            raise ForbiddenError("Utilisateur introuvable ou désactivé")
        conversation = conversation_service.get_for_user(db, conversation_id, user)

        if type_ == "conversation.join":
            manager.join(websocket, room)
            await manager.send(
                websocket, envelope("conversation.joined", conversation_id)
            )
        elif type_ == "message.send":
            content = MessageCreate.model_validate(data).content
            manager.join(websocket, room)  # l'expéditeur reçoit aussi les réponses
            if user.role is UserRole.CLIENT:
                await message_service.handle_client_message(
                    db, conversation, user, content, rasa
                )
            elif user.role is UserRole.AGENT:
                await message_service.post_agent_message(
                    db, conversation, user, content
                )
            else:
                raise ForbiddenError(
                    "Un administrateur ne participe pas aux conversations"
                )
        else:
            raise ClientRequestError(f"Type de message inconnu : {type_}")


async def _error(
    websocket: WebSocket, request: dict[str, Any], detail: str, **extra: Any
) -> None:
    conversation_id = (
        request.get("conversation_id") if isinstance(request, dict) else None
    )
    data = {
        "detail": detail,
        "request": request.get("type") if isinstance(request, dict) else None,
    }
    data.update(extra)
    await manager.send(
        websocket,
        envelope(
            "error", conversation_id if isinstance(conversation_id, int) else None, data
        ),
    )

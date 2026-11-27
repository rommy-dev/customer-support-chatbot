"""Connexions WebSocket ouvertes et salles de diffusion.

Salles (voir docs/conception/evenements.md, §3) :
- `conversation:{id}` : le client propriétaire et l'agent affecté (ou qui consulte) ;
- `role:agent` : tous les agents connectés ;
- `role:admin` : tous les administrateurs connectés (journal en direct).

Un utilisateur peut avoir plusieurs connexions (plusieurs onglets) : on garde donc
aussi les connexions par utilisateur, pour faire rejoindre une salle à toutes.
"""

import logging
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from fastapi import WebSocket, WebSocketDisconnect

from app.core.database import now
from app.models import UserRole

logger = logging.getLogger(__name__)


def conversation_room(conversation_id: int) -> str:
    return f"conversation:{conversation_id}"


def role_room(role: UserRole) -> str:
    return f"role:{role.value}"


def envelope(
    type_: str,
    conversation_id: int | None = None,
    data: dict[str, Any] | None = None,
    ts: datetime | None = None,
) -> dict[str, Any]:
    """Enveloppe commune des messages WebSocket, dans les deux sens."""
    return {
        "type": type_,
        "conversation_id": conversation_id,
        "data": data or {},
        "ts": (ts or now()).isoformat(),
    }


@dataclass(frozen=True, slots=True)
class Peer:
    """Utilisateur derrière une connexion (copié : pas d'objet SQLAlchemy partagé)."""

    user_id: int
    role: UserRole
    name: str


class ConnectionManager:
    def __init__(self) -> None:
        self._peers: dict[WebSocket, Peer] = {}
        self._rooms: dict[str, set[WebSocket]] = defaultdict(set)
        self._by_user: dict[int, set[WebSocket]] = defaultdict(set)

    # --- Connexions --------------------------------------------------------------

    async def connect(self, websocket: WebSocket, peer: Peer) -> None:
        await websocket.accept()
        self._peers[websocket] = peer
        self._by_user[peer.user_id].add(websocket)
        if peer.role is not UserRole.CLIENT:
            self.join(websocket, role_room(peer.role))

    def disconnect(self, websocket: WebSocket) -> None:
        peer = self._peers.pop(websocket, None)
        if peer is not None:
            self._by_user[peer.user_id].discard(websocket)
            if not self._by_user[peer.user_id]:
                del self._by_user[peer.user_id]
        for room in list(self._rooms):
            self._rooms[room].discard(websocket)
            if not self._rooms[room]:
                del self._rooms[room]

    def peer(self, websocket: WebSocket) -> Peer | None:
        return self._peers.get(websocket)

    @property
    def connection_count(self) -> int:
        return len(self._peers)

    # --- Salles ------------------------------------------------------------------

    def join(self, websocket: WebSocket, room: str) -> None:
        self._rooms[room].add(websocket)

    def leave(self, websocket: WebSocket, room: str) -> None:
        if room in self._rooms:
            self._rooms[room].discard(websocket)
            if not self._rooms[room]:
                del self._rooms[room]

    def join_user(self, user_id: int, room: str) -> None:
        """Fait rejoindre la salle à toutes les connexions de l'utilisateur."""
        for websocket in self._by_user.get(user_id, ()):
            self.join(websocket, room)

    def rooms_of(self, websocket: WebSocket) -> set[str]:
        return {room for room, members in self._rooms.items() if websocket in members}

    def is_in(self, websocket: WebSocket, room: str) -> bool:
        return websocket in self._rooms.get(room, ())

    # --- Envoi -------------------------------------------------------------------

    async def send(self, websocket: WebSocket, message: dict[str, Any]) -> None:
        try:
            await websocket.send_json(message)
        # Connexion fermée entre-temps : Starlette lève RuntimeError, uvicorn OSError.
        except (WebSocketDisconnect, RuntimeError, OSError):
            logger.info("Connexion WebSocket perdue, retirée des salles")
            self.disconnect(websocket)

    async def broadcast(
        self,
        rooms: list[str],
        message: dict[str, Any],
        *,
        exclude: WebSocket | None = None,
    ) -> int:
        """Envoie une seule fois à chaque membre des salles ; renvoie le nombre d'envois."""
        targets: set[WebSocket] = set()
        for room in rooms:
            targets |= self._rooms.get(room, set())
        if exclude is not None:
            targets.discard(exclude)
        for websocket in list(targets):
            await self.send(websocket, message)
        return len(targets)

    def clear(self) -> None:
        self._peers.clear()
        self._rooms.clear()
        self._by_user.clear()


manager = ConnectionManager()

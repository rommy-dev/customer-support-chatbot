"""RM3 : tâche de fond qui expire les conversations inactives.

Toutes les 60 s, elle publie `session.timeout` pour les conversations sans nouveau message
depuis `SESSION_TIMEOUT_MINUTES`. Les abonnés du bus font le reste : la machine à états
passe la conversation en ABANDONNEE (ou RESOLUE → FERMEE, sans évaluation), le journal
l'enregistre et les navigateurs sont prévenus.
"""

import asyncio
import logging
from collections.abc import Callable
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import now
from app.domain.state_machine import TRANSITIONS
from app.events import Event, EventType, event_bus
from app.models import Conversation

logger = logging.getLogger(__name__)

CHECK_INTERVAL_SECONDS = 60
# Les états que la machine à états fait expirer. Ni EN_ATTENTE_AGENT (la demande reste
# en file jusqu'à sa prise en charge), ni EN_COURS_AGENT (un humain s'en occupe).
EXPIRABLE_STATES = frozenset(
    state for state, row in TRANSITIONS.items() if EventType.SESSION_TIMEOUT in row
)


async def expire_idle_conversations(
    session_factory: Callable[[], Session], *, at: datetime | None = None
) -> int:
    """Publie `session.timeout` pour chaque conversation expirée à l'instant `at`."""
    minutes = settings.session_timeout_minutes
    cutoff = (at or now()) - timedelta(minutes=minutes)
    idle = select(Conversation.id).where(
        Conversation.state.in_(EXPIRABLE_STATES),
        Conversation.last_activity_at <= cutoff,
    )
    with session_factory() as db:
        candidates = list(db.scalars(idle.order_by(Conversation.id)))

    expired = 0
    for conversation_id in candidates:
        # Relu juste avant : un message ou une prise en charge a pu arriver entre-temps.
        with session_factory() as db:
            if db.scalar(idle.where(Conversation.id == conversation_id)) is None:
                continue
        await event_bus.publish(
            Event(
                type=EventType.SESSION_TIMEOUT,
                conversation_id=conversation_id,
                data={"inactive_minutes": minutes},
            )
        )
        expired += 1
    return expired


async def run_session_watcher(
    session_factory: Callable[[], Session],
    interval: float = CHECK_INTERVAL_SECONDS,
) -> None:
    """Boucle sans fin, démarrée et arrêtée avec l'application."""
    while True:
        await asyncio.sleep(interval)
        try:
            expired = await expire_idle_conversations(session_factory)
        except Exception:  # une erreur passagère ne doit pas arrêter la surveillance
            logger.exception("Échec de la vérification des sessions inactives")
        else:
            if expired:
                logger.info("%d conversation(s) expirée(s) (RM3)", expired)

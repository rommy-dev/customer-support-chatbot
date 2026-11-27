"""Bus d'événements asynchrone en mémoire (pattern Observer).

Les services publient des `Event` sans connaître leurs consommateurs ; les abonnés
(journal, machine à états, affectation, WebSocket) réagissent chacun de leur côté.
"""

import inspect
import logging
from collections import defaultdict
from collections.abc import Awaitable, Callable

from app.events.types import Event, EventType

logger = logging.getLogger(__name__)

# Un abonné reçoit l'événement ; il peut être asynchrone (cas normal) ou synchrone.
Handler = Callable[[Event], Awaitable[None] | None]


class EventBus:
    def __init__(self) -> None:
        self._subscribers: dict[EventType, list[Handler]] = defaultdict(list)
        self._wildcard: list[
            Handler
        ] = []  # abonnés à tous les types (journal, WebSocket)

    def subscribe(self, event_type: EventType, handler: Handler) -> None:
        """Abonne `handler` à un type d'événement. Un même abonné n'est jamais ajouté deux fois."""
        handlers = self._subscribers[event_type]
        if handler not in handlers:
            handlers.append(handler)

    def subscribe_all(self, handler: Handler) -> None:
        """Abonne `handler` à tous les types d'événements."""
        if handler not in self._wildcard:
            self._wildcard.append(handler)

    def unsubscribe(self, event_type: EventType | None, handler: Handler) -> None:
        """Retire un abonné (`event_type=None` pour un abonné à tous les types)."""
        if event_type is None:
            handlers = self._wildcard
        else:
            handlers = self._subscribers.get(event_type, [])
        if handler in handlers:
            handlers.remove(handler)

    def handlers_for(self, event_type: EventType) -> list[Handler]:
        """Abonnés appelés pour ce type : d'abord ceux à tous les types, puis les spécifiques."""
        return [*self._wildcard, *self._subscribers.get(event_type, [])]

    async def publish(self, event: Event) -> None:
        """Diffuse l'événement aux abonnés, **un par un, dans l'ordre d'abonnement**.

        L'ordre est garanti pour que le journal enregistre un événement avant ses
        conséquences (un abonné peut lui-même publier, ex. `conversation.state_changed`).
        L'échec d'un abonné est journalisé mais n'empêche pas les suivants d'être appelés.
        """
        # Copie : un abonné peut s'abonner ou se désabonner pendant la diffusion.
        for handler in self.handlers_for(event.type):
            try:
                result = handler(event)
                if inspect.isawaitable(result):
                    await result
            except Exception:
                logger.exception(
                    "Échec de l'abonné %s sur %s (conversation %s)",
                    getattr(handler, "__qualname__", repr(handler)),
                    event.type.value,
                    event.conversation_id,
                )

    def clear(self) -> None:
        """Retire tous les abonnés (utile dans les tests et à l'arrêt de l'application)."""
        self._subscribers.clear()
        self._wildcard.clear()


# Instance unique partagée par toute l'application ; les abonnés sont branchés au démarrage.
event_bus = EventBus()

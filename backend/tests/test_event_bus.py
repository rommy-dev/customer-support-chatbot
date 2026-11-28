"""Tests unitaires du bus d'événements : abonnement, ordre, isolation des erreurs, publication en chaîne."""

import logging

import pytest

from app.core.config import settings
from app.events import ActorRole, Event, EventBus, EventType

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def bus() -> EventBus:
    return EventBus()


def make_event(event_type: EventType = EventType.MESSAGE_RECEIVED, **fields) -> Event:
    return Event(
        type=event_type, conversation_id=fields.pop("conversation_id", 1), **fields
    )


# --- Event ---------------------------------------------------------------------


async def test_event_defaults_to_system_actor_and_project_timezone() -> None:
    event = make_event()

    assert event.actor_role is ActorRole.SYSTEM
    assert event.actor_id is None
    assert event.data == {}
    assert event.ts.utcoffset() == settings.tz.utcoffset(event.ts)


async def test_event_to_dict_is_serializable() -> None:
    event = make_event(
        actor_role=ActorRole.CLIENT, actor_id=7, data={"content": "Bonjour"}
    )

    payload = event.to_dict()

    assert payload["type"] == "message.received"
    assert payload["conversation_id"] == 1
    assert payload["actor_role"] == "client"
    assert payload["actor_id"] == 7
    assert payload["data"] == {"content": "Bonjour"}
    assert payload["ts"] == event.ts.isoformat()


async def test_event_is_journaled_only_when_linked_to_a_conversation() -> None:
    assert make_event().is_journaled
    assert not make_event(conversation_id=None).is_journaled
    assert not make_event(EventType.AGENT_AVAILABILITY_CHANGED).is_journaled


# --- Abonnement et diffusion -------------------------------------------------------


async def test_publish_calls_only_subscribers_of_the_event_type(bus: EventBus) -> None:
    received: list[EventType] = []

    async def on_message(event: Event) -> None:
        received.append(event.type)

    async def on_closed(event: Event) -> None:
        received.append(event.type)

    bus.subscribe(EventType.MESSAGE_RECEIVED, on_message)
    bus.subscribe(EventType.CONVERSATION_CLOSED, on_closed)

    await bus.publish(make_event(EventType.MESSAGE_RECEIVED))

    assert received == [EventType.MESSAGE_RECEIVED]


async def test_publish_without_subscriber_does_nothing(bus: EventBus) -> None:
    await bus.publish(make_event())  # ne lève pas


async def test_subscribe_all_receives_every_event_type(bus: EventBus) -> None:
    received: list[EventType] = []

    async def journal(event: Event) -> None:
        received.append(event.type)

    bus.subscribe_all(journal)

    await bus.publish(make_event(EventType.SESSION_STARTED))
    await bus.publish(make_event(EventType.CONVERSATION_ESCALATED))

    assert received == [EventType.SESSION_STARTED, EventType.CONVERSATION_ESCALATED]


async def test_handlers_run_in_subscription_order_wildcard_first(bus: EventBus) -> None:
    calls: list[str] = []

    async def state_machine(event: Event) -> None:
        calls.append("state_machine")

    async def assignment(event: Event) -> None:
        calls.append("assignment")

    async def journal(event: Event) -> None:
        calls.append("journal")

    bus.subscribe(EventType.CONVERSATION_ESCALATED, state_machine)
    bus.subscribe(EventType.CONVERSATION_ESCALATED, assignment)
    bus.subscribe_all(journal)

    await bus.publish(make_event(EventType.CONVERSATION_ESCALATED))

    assert calls == ["journal", "state_machine", "assignment"]


async def test_same_handler_is_not_subscribed_twice(bus: EventBus) -> None:
    calls: list[Event] = []

    async def handler(event: Event) -> None:
        calls.append(event)

    bus.subscribe(EventType.MESSAGE_SENT, handler)
    bus.subscribe(EventType.MESSAGE_SENT, handler)
    bus.subscribe_all(handler)
    bus.subscribe_all(handler)

    await bus.publish(make_event(EventType.MESSAGE_SENT))

    # une fois en tant qu'abonné global, une fois en tant qu'abonné spécifique
    assert len(calls) == 2


async def test_sync_handler_is_supported(bus: EventBus) -> None:
    received: list[Event] = []
    bus.subscribe(EventType.MESSAGE_SENT, received.append)

    event = make_event(EventType.MESSAGE_SENT)
    await bus.publish(event)

    assert received == [event]


async def test_unsubscribe_stops_delivery(bus: EventBus) -> None:
    received: list[Event] = []

    async def handler(event: Event) -> None:
        received.append(event)

    bus.subscribe(EventType.MESSAGE_SENT, handler)
    bus.subscribe_all(handler)
    bus.unsubscribe(EventType.MESSAGE_SENT, handler)
    bus.unsubscribe(None, handler)
    bus.unsubscribe(EventType.SESSION_TIMEOUT, handler)  # jamais abonné : ignoré

    await bus.publish(make_event(EventType.MESSAGE_SENT))

    assert received == []


async def test_clear_removes_all_subscribers(bus: EventBus) -> None:
    received: list[Event] = []
    bus.subscribe(EventType.MESSAGE_SENT, received.append)
    bus.subscribe_all(received.append)

    bus.clear()
    await bus.publish(make_event(EventType.MESSAGE_SENT))

    assert received == []


# --- Robustesse ----------------------------------------------------------------


async def test_failing_handler_does_not_block_the_others(
    bus: EventBus, caplog: pytest.LogCaptureFixture
) -> None:
    received: list[Event] = []

    async def broken(event: Event) -> None:
        raise RuntimeError("panne simulée")

    async def healthy(event: Event) -> None:
        received.append(event)

    bus.subscribe(EventType.MESSAGE_RECEIVED, broken)
    bus.subscribe(EventType.MESSAGE_RECEIVED, healthy)

    with caplog.at_level(logging.ERROR, logger="app.events.bus"):
        await bus.publish(make_event(EventType.MESSAGE_RECEIVED))

    assert len(received) == 1
    assert "broken" in caplog.text
    assert "message.received" in caplog.text


async def test_handler_can_publish_a_follow_up_event(bus: EventBus) -> None:
    """Chaîne du catalogue : la machine à états publie `state_changed` pendant la diffusion."""
    journal: list[EventType] = []

    async def record(event: Event) -> None:
        journal.append(event.type)

    async def state_machine(event: Event) -> None:
        await bus.publish(
            make_event(
                EventType.CONVERSATION_STATE_CHANGED,
                data={
                    "from": "NOUVELLE",
                    "to": "EN_COURS_BOT",
                    "trigger": event.type.value,
                },
            )
        )

    bus.subscribe_all(record)
    bus.subscribe(EventType.MESSAGE_RECEIVED, state_machine)

    await bus.publish(make_event(EventType.MESSAGE_RECEIVED))

    # le journal enregistre la cause avant sa conséquence
    assert journal == [EventType.MESSAGE_RECEIVED, EventType.CONVERSATION_STATE_CHANGED]


async def test_handler_subscribing_during_publish_is_not_called_for_current_event(
    bus: EventBus,
) -> None:
    late_calls: list[Event] = []

    async def late(event: Event) -> None:
        late_calls.append(event)

    async def subscriber_adder(event: Event) -> None:
        bus.subscribe(EventType.MESSAGE_SENT, late)

    bus.subscribe(EventType.MESSAGE_SENT, subscriber_adder)

    await bus.publish(make_event(EventType.MESSAGE_SENT))
    assert late_calls == []

    await bus.publish(make_event(EventType.MESSAGE_SENT))
    assert len(late_calls) == 1

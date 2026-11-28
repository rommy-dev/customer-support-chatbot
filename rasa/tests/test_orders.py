"""Suivi de commande : validation du formulaire et statut, sans backend réel."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

import pytest
import requests
import yaml
from rasa_sdk import Tracker
from rasa_sdk.executor import CollectingDispatcher

from actions import orders
from actions.orders import ActionOrderStatus, ValidateOrderStatusForm, describe, fetch_order

ORDER = {
    "id": "CMD-10007",
    "status": "expediee",
    "amount": "152000.00",
    "ordered_at": "2026-11-25T10:00:00+03:00",
    "delivered_at": None,
}


def tracker(order_id: Optional[str] = None, token: Optional[str] = "jeton") -> Tracker:
    return Tracker(
        sender_id="test",
        slots={"order_id": order_id},
        latest_message={"metadata": {"orders_token": token} if token else {}},
        events=[],
        paused=False,
        followup_action=None,
        active_loop={},
        latest_action_name="action_listen",
    )


@pytest.fixture
def backend(monkeypatch: pytest.MonkeyPatch):
    """Remplace l'appel HTTP : `backend(code, corps)` fixe la réponse de l'API."""
    calls: List[Dict[str, Any]] = []

    def answer(code: int, body: Any = None) -> List[Dict[str, Any]]:
        def fake_get(url: str, **kwargs: Any) -> requests.Response:
            calls.append({"url": url, **kwargs})
            response = requests.Response()
            response.status_code = code
            response.json = lambda: body  # type: ignore[method-assign]
            return response

        monkeypatch.setattr(orders.requests, "get", fake_get)
        return calls

    return answer


def validate(value: str, current: Tracker):
    dispatcher = CollectingDispatcher()
    result = ValidateOrderStatusForm().validate_order_id(value, dispatcher, current, {})
    return result["order_id"], dispatcher.messages


def run_status(current: Tracker):
    dispatcher = CollectingDispatcher()
    events = ActionOrderStatus().run(dispatcher, current, {})
    return dispatcher.messages, {e["name"]: e["value"] for e in events}


def test_existing_order_is_accepted_and_normalized(backend):
    calls = backend(200, ORDER)

    value, messages = validate(" cmd-10007 ", tracker())

    assert value == "CMD-10007"
    assert messages == []
    assert calls[0]["url"].endswith("/api/orders/CMD-10007")
    assert calls[0]["headers"] == {"Authorization": "Bearer jeton"}


@pytest.mark.parametrize("value", ["10007", "CMD-1", "CMD-10007/../../auth"])
def test_wrong_format_is_rejected_without_calling_the_api(backend, value):
    calls = backend(200, ORDER)

    accepted, messages = validate(value, tracker())

    assert accepted is None
    assert "format" in messages[0]["text"]
    assert calls == []


def test_unknown_order_is_asked_again(backend):
    backend(404)

    value, messages = validate("CMD-99999", tracker())

    assert value is None
    assert "CMD-99999" in messages[0]["text"]
    assert [button["payload"] for button in messages[0]["buttons"]] == ["/deny", "/request_human"]


def test_status_is_given_then_the_number_is_forgotten(backend):
    backend(200, ORDER)

    messages, slots = run_status(tracker("CMD-10007"))

    assert messages[0]["text"] == (
        "Votre commande CMD-10007 a été expédiée, elle est en route. "
        "Passée le 25/11/2026, montant : 152 000 Ar."
    )
    assert slots["order_id"] is None


def test_delivered_order_gives_the_delivery_date():
    delivered = {**ORDER, "status": "livree", "delivered_at": "2026-11-27T09:00:00+03:00"}

    assert "livrée le 27/11/2026" in describe(delivered)


@pytest.mark.parametrize("code", [401, 500])
def test_backend_error_offers_a_human(backend, code):
    backend(code)

    messages, _ = run_status(tracker("CMD-10007"))

    assert "pour le moment" in messages[0]["text"]
    assert messages[0]["buttons"][0]["payload"] == "/request_human"


def test_without_token_nothing_is_requested(backend):
    calls = backend(200, ORDER)

    assert fetch_order("CMD-10007", None) == (orders.UNAVAILABLE, None)
    assert calls == []


def test_domain_declares_the_order_actions():
    domain = yaml.safe_load(
        (Path(__file__).resolve().parents[1] / "domain.yml").read_text(encoding="utf-8")
    )
    for action in (ValidateOrderStatusForm(), ActionOrderStatus()):
        assert action.name() in domain["actions"]

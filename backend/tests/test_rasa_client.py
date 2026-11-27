"""Tests du client Rasa avec un transport HTTPX simulé (aucun serveur Rasa nécessaire)."""

import json

import httpx
import pytest

from app.services.rasa_client import (
    NluResult,
    QuickReply,
    RasaClient,
    RasaUnavailableError,
    parse_nlu,
    parse_replies,
    sender_id_for,
)

pytestmark = pytest.mark.anyio

WEBHOOK = [
    {
        "recipient_id": "conversation-7",
        "text": "Bonjour ! Comment puis-je vous aider ?",
        "buttons": [
            {"title": "Livraison", "payload": '/ask_faq{"faq_topic": "livraison"}'}
        ],
    },
    {"recipient_id": "conversation-7", "text": "Choisissez un thème."},
]
TRACKER = {
    "latest_message": {
        "text": "bonjour",
        "intent": {"name": "greet", "confidence": 0.98765},
        "intent_ranking": [{"name": "greet", "confidence": 0.98765}],
    }
}


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


def make_client(handler) -> RasaClient:
    return RasaClient("http://rasa.test/", transport=httpx.MockTransport(handler))


async def test_process_calls_webhook_then_tracker() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if request.url.path == "/webhooks/rest/webhook":
            return httpx.Response(200, json=WEBHOOK)
        return httpx.Response(200, json=TRACKER)

    response = await make_client(handler).process("conversation-7", "bonjour")

    assert [(r.method, r.url.path) for r in requests] == [
        ("POST", "/webhooks/rest/webhook"),
        ("GET", "/conversations/conversation-7/tracker"),
    ]
    assert json.loads(requests[0].content) == {
        "sender": "conversation-7",
        "message": "bonjour",
    }
    assert [reply.text for reply in response.replies] == [
        "Bonjour ! Comment puis-je vous aider ?",
        "Choisissez un thème.",
    ]
    assert response.replies[0].buttons == [
        QuickReply("Livraison", '/ask_faq{"faq_topic": "livraison"}')
    ]
    assert response.nlu == NluResult("greet", 0.9877)
    assert response.escalation_reason is None


@pytest.mark.parametrize(
    "handler",
    [
        lambda request: httpx.Response(500, text="boom"),
        lambda request: httpx.Response(200, json={"pas": "une liste"}),
        lambda request: httpx.Response(200, text="pas du json"),
    ],
    ids=["erreur-500", "format-inattendu", "json-illisible"],
)
async def test_bad_responses_raise_rasa_unavailable(handler) -> None:
    with pytest.raises(RasaUnavailableError):
        await make_client(handler).process("conversation-1", "bonjour")


async def test_connection_error_raises_rasa_unavailable() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connexion refusée", request=request)

    with pytest.raises(RasaUnavailableError):
        await make_client(handler).process("conversation-1", "bonjour")


# --- Analyse des réponses ----------------------------------------------------------


async def test_custom_escalation_message_gives_the_reason() -> None:
    replies, reason = parse_replies(
        [
            {"text": "Je vous mets en relation avec un conseiller."},
            {"custom": {"type": "escalation", "reason": "request_human"}},
        ]
    )

    assert [r.text for r in replies] == ["Je vous mets en relation avec un conseiller."]
    assert reason == "request_human"


async def test_rasa_complaint_reason_is_mapped_to_backend_value() -> None:
    _, reason = parse_replies(
        [{"custom": {"type": "escalation", "reason": "complaint"}}]
    )
    assert reason == "complain"


async def test_fallback_confidence_is_the_best_real_intent() -> None:
    nlu = parse_nlu(
        {
            "latest_message": {
                "intent": {"name": "nlu_fallback", "confidence": 0.4},
                "intent_ranking": [
                    {"name": "nlu_fallback", "confidence": 0.4},
                    {"name": "ask_faq", "confidence": 0.23},
                    {"name": "greet", "confidence": 0.11},
                ],
            }
        }
    )

    assert nlu == NluResult("nlu_fallback", 0.23)
    assert nlu.is_low_confidence(0.4)


async def test_empty_tracker_gives_no_intent() -> None:
    assert parse_nlu({}) == NluResult(None, 0.0)


@pytest.mark.parametrize(
    ("nlu", "low"),
    [
        (NluResult("ask_faq", 0.39), True),
        (NluResult("ask_faq", 0.4), False),
        (NluResult("nlu_fallback", 0.9), True),
    ],
)
async def test_low_confidence_threshold(nlu: NluResult, low: bool) -> None:
    assert nlu.is_low_confidence(0.4) is low


async def test_one_rasa_tracker_per_conversation() -> None:
    assert sender_id_for(12) == "conversation-12"

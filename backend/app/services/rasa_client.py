"""Client HTTP asynchrone vers le serveur Rasa (lancé avec `rasa run --enable-api`).

Deux appels par message du client :
1. `POST /webhooks/rest/webhook` : Rasa choisit et renvoie les réponses du bot ;
2. `GET /conversations/{id}/tracker` : on y lit l'intention et la confiance du message,
   que le webhook ne renvoie pas. Le backend applique ainsi RM1 lui-même.
"""

import logging
from dataclasses import dataclass, field
from typing import Any

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)

FALLBACK_INTENT = "nlu_fallback"

# Motifs envoyés par les actions Rasa → valeurs de EscalationReason côté backend.
_REASON_ALIASES = {"complaint": "complain"}


class RasaUnavailableError(Exception):
    """Rasa ne répond pas, répond en erreur ou renvoie une réponse illisible."""


@dataclass(frozen=True, slots=True)
class QuickReply:
    title: str
    payload: str


@dataclass(frozen=True, slots=True)
class BotReply:
    text: str
    buttons: list[QuickReply] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class NluResult:
    """Intention retenue pour le dernier message du client.

    Quand le FallbackClassifier se déclenche, `intent` vaut `nlu_fallback` et
    `confidence` est celle de la meilleure « vraie » intention (celle qui était trop faible).
    """

    intent: str | None
    confidence: float

    def is_low_confidence(self, threshold: float) -> bool:
        return self.intent == FALLBACK_INTENT or self.confidence < threshold


@dataclass(frozen=True, slots=True)
class RasaResponse:
    replies: list[BotReply]
    nlu: NluResult
    # Renseigné quand une action Rasa a escaladé (message custom {"type": "escalation"}).
    escalation_reason: str | None = None


def parse_replies(payload: Any) -> tuple[list[BotReply], str | None]:
    """Réponses du webhook REST → textes du bot + motif d'escalade éventuel."""
    if not isinstance(payload, list):
        raise RasaUnavailableError("Réponse du webhook Rasa inattendue")
    replies: list[BotReply] = []
    reason: str | None = None
    for item in payload:
        custom = item.get("custom")
        if isinstance(custom, dict) and custom.get("type") == "escalation":
            raw = str(custom.get("reason") or "request_human")
            reason = _REASON_ALIASES.get(raw, raw)
        if item.get("text"):
            buttons = [
                QuickReply(title=str(b["title"]), payload=str(b["payload"]))
                for b in item.get("buttons") or []
                if "title" in b and "payload" in b
            ]
            replies.append(BotReply(text=item["text"], buttons=buttons))
    return replies, reason


def parse_nlu(tracker: Any) -> NluResult:
    """`latest_message` du tracker → intention et confiance réelle."""
    latest = (tracker or {}).get("latest_message") or {}
    intent = latest.get("intent") or {}
    name = intent.get("name")
    confidence = float(intent.get("confidence") or 0.0)
    if name == FALLBACK_INTENT:
        # La confiance de nlu_fallback est le seuil lui-même : on garde la vraie meilleure.
        ranking = [
            r
            for r in latest.get("intent_ranking") or []
            if r.get("name") != FALLBACK_INTENT
        ]
        confidence = float(ranking[0].get("confidence") or 0.0) if ranking else 0.0
    return NluResult(intent=name, confidence=round(confidence, 4))


class RasaClient:
    def __init__(
        self,
        base_url: str = settings.rasa_url,
        *,
        timeout: float = settings.rasa_timeout_seconds,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._transport = (
            transport  # remplacé par un httpx.MockTransport dans les tests
        )

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            base_url=self.base_url, timeout=self.timeout, transport=self._transport
        )

    async def process(
        self, sender_id: str, text: str, metadata: dict[str, str] | None = None
    ) -> RasaResponse:
        """Envoie le message à Rasa et renvoie ses réponses avec l'analyse NLU.

        `metadata` accompagne le message jusqu'aux actions (jeton de suivi de commande).
        """
        try:
            async with self._client() as http:
                sent = await http.post(
                    "/webhooks/rest/webhook",
                    json={"sender": sender_id, "message": text}
                    | ({"metadata": metadata} if metadata else {}),
                )
                sent.raise_for_status()
                replies, reason = parse_replies(sent.json())

                tracker = await http.get(f"/conversations/{sender_id}/tracker")
                tracker.raise_for_status()
                nlu = parse_nlu(tracker.json())
        except (httpx.HTTPError, ValueError) as error:
            logger.warning("Rasa indisponible pour %s : %s", sender_id, error)
            raise RasaUnavailableError(str(error)) from error
        return RasaResponse(replies=replies, nlu=nlu, escalation_reason=reason)


def sender_id_for(conversation_id: int) -> str:
    """Identifiant Rasa d'une conversation : un tracker par conversation du backend."""
    return f"conversation-{conversation_id}"


rasa_client = RasaClient()


def get_rasa_client() -> RasaClient:
    """Dépendance FastAPI, remplacée par un faux client dans les tests."""
    return rasa_client

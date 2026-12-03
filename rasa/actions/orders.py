"""Suivi de commande : validation du formulaire et statut, via l'API du backend.

Le backend joint à chaque message du client un jeton de courte durée limité à la lecture
de ses commandes (métadonnée `orders_token`). L'API ne répond donc que pour les commandes
du client qui parle : celle d'un autre est « introuvable ».
"""

from __future__ import annotations

import logging
import os
import re
from datetime import datetime
from typing import Any, Dict, List, Optional, Text, Tuple

import requests
from rasa_sdk import Action, FormValidationAction, Tracker
from rasa_sdk.events import EventType, SlotSet
from rasa_sdk.executor import CollectingDispatcher

logger = logging.getLogger(__name__)

# Même format que la regex `order_id` du NLU et que le modèle Order du backend.
ORDER_ID_PATTERN = re.compile(r"^CMD-\d{5}$")
TIMEOUT_SECONDS = 4

FOUND, NOT_FOUND, UNAVAILABLE = "found", "not_found", "unavailable"

HUMAN_BUTTON = {"title": "Parler à un conseiller", "payload": "/request_human"}
CANCEL_BUTTON = {"title": "Annuler", "payload": "/deny"}


def backend_url() -> Text:
    return os.getenv("BACKEND_URL", "http://localhost:8000").rstrip("/")


def fetch_order(order_id: Text, token: Optional[Text]) -> Tuple[Text, Optional[Dict]]:
    """`(FOUND, commande)`, `(NOT_FOUND, None)` ou `(UNAVAILABLE, None)`."""
    if not token:  # ex. `rasa shell` : aucun client identifié
        return UNAVAILABLE, None
    try:
        response = requests.get(
            f"{backend_url()}/api/orders/{order_id}",
            headers={"Authorization": f"Bearer {token}"},
            timeout=TIMEOUT_SECONDS,
        )
        if response.status_code == 404:
            return NOT_FOUND, None
        response.raise_for_status()
        return FOUND, response.json()
    except (requests.RequestException, ValueError) as error:
        logger.warning("Commande %s non consultable : %s", order_id, error)
        return UNAVAILABLE, None


def orders_token(tracker: Tracker) -> Optional[Text]:
    return (tracker.latest_message.get("metadata") or {}).get("orders_token")


def not_found_text(order_id: Text) -> Text:
    return f"Je ne trouve aucune commande {order_id} à votre nom. Vérifiez le numéro."


def _day(value: Text) -> Text:
    return datetime.fromisoformat(value).strftime("%d/%m/%Y")


def describe(order: Dict[Text, Any]) -> Text:
    """Réponse au client, sans rien promettre que la base ne sache pas (délais…)."""
    amount = f"{round(float(order['amount'])):,}".replace(",", " ")
    status = {
        "en_preparation": "est en préparation",
        "expediee": "a été expédiée, elle est en route",
        "livree": "a été livrée"
        + (f" le {_day(order['delivered_at'])}" if order.get("delivered_at") else ""),
        "annulee": "a été annulée",
    }.get(order["status"], f"a le statut « {order['status']} »")
    return (
        f"Votre commande {order['id']} {status}. "
        f"Passée le {_day(order['ordered_at'])}, montant : {amount} Ar."
    )


class ValidateOrderStatusForm(FormValidationAction):
    """Format puis existence du numéro ; sinon le formulaire le redemande."""

    def name(self) -> Text:
        return "validate_order_status_form"

    def validate_order_id(
        self,
        slot_value: Any,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> Dict[Text, Any]:
        order_id = str(slot_value or "").strip().upper()
        buttons = [CANCEL_BUTTON, HUMAN_BUTTON]
        if not ORDER_ID_PATTERN.match(order_id):
            dispatcher.utter_message(
                text="Ce numéro n'a pas le bon format : CMD suivi de 5 chiffres (ex. CMD-12345).",
                buttons=buttons,
            )
            return {"order_id": None}
        status, _ = fetch_order(order_id, orders_token(tracker))
        if status == NOT_FOUND:
            dispatcher.utter_message(text=not_found_text(order_id), buttons=buttons)
            return {"order_id": None}
        # Service injoignable : on n'insiste pas, action_order_status l'expliquera.
        return {"order_id": order_id}


class ActionOrderStatus(Action):
    def name(self) -> Text:
        return "action_order_status"

    def run(
        self,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> List[EventType]:
        # Le numéro est oublié ensuite : la prochaine demande le redemandera.
        events: List[EventType] = [SlotSet("order_id", None), SlotSet("fallback_count", 0.0)]
        order_id = tracker.get_slot("order_id")
        if not order_id:
            return events

        status, order = fetch_order(order_id, orders_token(tracker))
        if status == FOUND:
            dispatcher.utter_message(text=describe(order))
        elif status == NOT_FOUND:
            dispatcher.utter_message(text=not_found_text(order_id), buttons=[HUMAN_BUTTON])
        else:
            dispatcher.utter_message(
                text="Je ne peux pas consulter vos commandes pour le moment.",
                buttons=[HUMAN_BUTTON],
            )
        return events

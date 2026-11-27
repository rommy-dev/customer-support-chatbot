"""Incompréhension et escalade vers un conseiller humain (règle RM1).

RM1 : la conversation est escaladée quand le client demande un humain (request_human),
fait une réclamation (complain) ou n'est pas compris deux fois de suite (nlu_fallback).

Après une escalade, le bot se met en pause (ConversationPaused) : c'est l'agent qui
répond. Un message « custom » {"type": "escalation", "reason": ...} accompagne la
réponse pour que le backend sache pourquoi la conversation est transmise.
"""

from __future__ import annotations

from typing import Any, Dict, List, Text

from rasa_sdk import Action, Tracker
from rasa_sdk.events import ActiveLoop, ConversationPaused, EventType, SlotSet
from rasa_sdk.executor import CollectingDispatcher

FALLBACK_INTENT = "nlu_fallback"

# Nombre d'incompréhensions consécutives qui déclenche l'escalade (RM1).
FALLBACK_LIMIT = 2

# Motif de l'escalade transmis au backend (événement escalation.requested).
REASON_REQUEST_HUMAN = "request_human"
REASON_COMPLAINT = "complaint"
REASON_LOW_CONFIDENCE = "low_confidence"

REASON_BY_INTENT = {
    "request_human": REASON_REQUEST_HUMAN,
    "complain": REASON_COMPLAINT,
    FALLBACK_INTENT: REASON_LOW_CONFIDENCE,
}


def consecutive_fallbacks(tracker: Tracker) -> int:
    """Nombre de derniers messages du client classés nlu_fallback, sans interruption.

    Calculé à partir du tracker plutôt que d'un compteur : n'importe quel message compris
    (y compris une simple politesse) remet ainsi le compte à zéro, comme le demande RM1.
    """
    count = 0
    for event in reversed(tracker.events):
        if event.get("event") != "user":
            continue
        intent = (event.get("parse_data") or {}).get("intent") or {}
        if intent.get("name") != FALLBACK_INTENT:
            break
        count += 1
    return count


def escalate(
    dispatcher: CollectingDispatcher, tracker: Tracker, reason: Text
) -> List[EventType]:
    """Annonce la mise en relation, prévient le backend et met le bot en pause."""
    dispatcher.utter_message(response="utter_escalated")
    dispatcher.utter_message(json_message={"type": "escalation", "reason": reason})

    events: List[EventType] = []
    # Escalade au milieu du suivi de commande : on ferme le formulaire.
    if tracker.active_loop.get("name"):
        events += [ActiveLoop(None), SlotSet("requested_slot", None)]
    events += [
        SlotSet("escalated", True),
        SlotSet("fallback_count", 0.0),
        ConversationPaused(),
    ]
    return events


class ActionHandleFallback(Action):
    """1re incompréhension → demande de reformulation ; 2e consécutive → escalade."""

    def name(self) -> Text:
        return "action_handle_fallback"

    def run(
        self,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> List[EventType]:
        count = consecutive_fallbacks(tracker)
        if count >= FALLBACK_LIMIT:
            return escalate(dispatcher, tracker, REASON_LOW_CONFIDENCE)

        dispatcher.utter_message(response="utter_ask_rephrase")
        return [SlotSet("fallback_count", float(count))]


class ActionEscalate(Action):
    """Demande explicite d'un conseiller ou réclamation."""

    def name(self) -> Text:
        return "action_escalate"

    def run(
        self,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> List[EventType]:
        intent = (tracker.latest_message.get("intent") or {}).get("name")
        reason = REASON_BY_INTENT.get(intent, REASON_REQUEST_HUMAN)
        return escalate(dispatcher, tracker, reason)

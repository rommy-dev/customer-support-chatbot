"""Début d'une session Rasa (nouvelle conversation, ou session expirée après 15 min).

Remplace l'action par défaut pour repartir de slots propres : pas d'escalade en cours,
compteur d'incompréhensions à zéro. Aucun message n'est envoyé ici : l'action s'exécute
avant que le premier message du client soit lu, un accueil ferait donc doublon avec la
réponse à « Bonjour ». À l'ouverture d'une conversation, le backend envoie « /greet »
pour afficher l'accueil et les boutons de thèmes (utter_greet).
"""

from __future__ import annotations

from typing import Any, Dict, List, Text

from rasa_sdk import Action, Tracker
from rasa_sdk.events import ActionExecuted, EventType, SessionStarted, SlotSet
from rasa_sdk.executor import CollectingDispatcher


class ActionSessionStart(Action):
    def name(self) -> Text:
        return "action_session_start"

    def run(
        self,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> List[EventType]:
        return [
            SessionStarted(),
            SlotSet("escalated", False),
            SlotSet("fallback_count", 0.0),
            # Rasa attend le prochain message du client.
            ActionExecuted("action_listen"),
        ]

"""Point d'entrée du serveur d'actions (`rasa run actions`).

rasa_sdk enregistre toutes les sous-classes d'Action du paquet `actions` ; ce module les
importe explicitement pour donner la liste complète en un seul endroit.
"""

from actions.escalation import ActionEscalate, ActionHandleFallback
from actions.faq import ActionAnswerFaq
from actions.orders import ActionOrderStatus, ValidateOrderStatusForm
from actions.session import ActionSessionStart

__all__ = [
    "ActionAnswerFaq",
    "ActionEscalate",
    "ActionHandleFallback",
    "ActionOrderStatus",
    "ActionSessionStart",
    "ValidateOrderStatusForm",
]

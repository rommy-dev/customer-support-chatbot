"""Conversations de démo de Tsenako, rejouées avec `ConversationReplay`.

Couverture voulue pour la démo et le livre :
- tous les états de la machine à états (dont une conversation active par état actif) ;
- les trois motifs d'escalade de RM1 et les deux modes d'affectation de RM2 ;
- une escalade en attente dans la file, une prise en charge en cours ;
- des évaluations de 1 à 5 et des conversations fermées sans évaluation (RM3).

RM4 : chaque client a au plus une conversation active (les plus récentes, il y a
quelques minutes). Relancer le seed juste avant une démo, car le `session_watcher`
(RM3) abandonne les conversations inactives depuis 15 minutes.
"""

import json
from collections.abc import Callable
from datetime import datetime, timedelta
from functools import cache

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import Conversation, Order, OrderStatus, User
from scripts.replay import ConversationReplay
from scripts.timeline import ago

Users = Callable[[str], User]

# Réponses du bot recopiées de rasa/domain.yml (1re variante) : le journal et l'historique
# de démo montrent exactement ce que l'assistant répond.
SORRY = "Je suis sincèrement désolé pour ce désagrément."
REPHRASE = "Je n'ai pas bien compris. Pouvez-vous reformuler votre question ?"
ASK_ORDER_ID = "Quel est votre numéro de commande (format CMD-12345) ?"
GOODBYE = "Au revoir et merci de votre visite chez Tsenako !"
GOODBYE_DAY = "Bonne journée, à bientôt sur Tsenako !"


@cache
def _faq_answers() -> dict[str, str]:
    with open(settings.faq_path, encoding="utf-8") as file:
        return {entry["id"]: entry["answer"] for entry in json.load(file)["entries"]}


def faq_answer(entry_id: str) -> str:
    """Réponse de knowledge_base/faq.json, lue comme le fait action_answer_faq."""
    return _faq_answers()[entry_id]


def _day(value: datetime) -> str:
    return value.astimezone(settings.tz).strftime("%d/%m/%Y")


def order_status(order: Order) -> str:
    """Même texte que `describe()` de rasa/actions/orders.py (action_order_status)."""
    amount = f"{round(order.amount):,}".replace(",", " ")
    status = {
        OrderStatus.EN_PREPARATION: "est en préparation",
        OrderStatus.EXPEDIEE: "a été expédiée, elle est en route",
        OrderStatus.LIVREE: "a été livrée"
        + (f" le {_day(order.delivered_at)}" if order.delivered_at else ""),
        OrderStatus.ANNULEE: "a été annulée",
    }[order.status]
    return (
        f"Votre commande {order.id} {status}. "
        f"Passée le {_day(order.ordered_at)}, montant : {amount} Ar."
    )


def build_demo_conversations(db: Session, user: Users) -> list[Conversation]:
    """`user("rova")` renvoie le compte dont l'email commence par « rova »."""

    def start(
        client: str, *, days: float = 0, minutes: float = 0
    ) -> ConversationReplay:
        # `days` : jours de démo ; `minutes` : minutes réelles (conversations actives).
        started = ago(days) - timedelta(minutes=minutes)
        return ConversationReplay(db, user(client), started).greet()

    replays = [
        # 1. FAQ livraison, au revoir, très satisfait
        start("rova", days=10)
        .client_says(
            "Bonjour, quels sont les délais de livraison à Tana ?", "ask_faq", 0.94
        )
        .bot(faq_answer("livraison-delais"))
        .client_says("Parfait, merci. Au revoir !", "goodbye", 0.97)
        .bot(GOODBYE)
        .close()
        .feedback(5),
        # 2. Réclamation : colis cassé → affectation automatique → résolu
        start("nirina", days=8)
        .client_says(
            "Mon colis est arrivé cassé, c'est inadmissible !", "complain", 0.91
        )
        .bot(SORRY)
        .escalated()
        .assign(user("fanja"))
        .agent_says(
            "Bonjour Nirina, je suis Fanja. Pouvez-vous me donner le numéro de commande ?"
        )
        .client_says("C'est la CMD-10011, la bouilloire.", "inform")
        .agent_says(
            "Merci. Je vous envoie un bon de retour gratuit et un remplacement part demain."
        )
        .client_says("D'accord, merci beaucoup.", "thank")
        .agent_says("Avec plaisir, bonne journée !")
        .close(by_agent=True)
        .feedback(4),
        # 3. Deux incompréhensions (RM1) → prise en charge manuelle → fermée sans évaluation
        start("haja", days=6)
        .client_says("euh le truc là", "nlu_fallback", 0.18)
        .bot(REPHRASE)
        .client_says("bah le machin de la dernière fois", "nlu_fallback", 0.12)
        .escalated()
        .assign(user("tiana"), mode="manuel", after=240)
        .agent_says("Bonjour Haja, je suis Tiana. Comment puis-je vous aider ?")
        .client_says(
            "Je voulais savoir si ma commande CMD-10004 est bien livrée.", "inform"
        )
        .agent_says(
            f"Oui, elle a été livrée le {_day(db.get(Order, 'CMD-10004').delivered_at)}. "
            "Autre chose ?"
        )
        .client_says("Non c'est tout.", "deny")
        .close(by_agent=True)
        .timeout(),
        # 4. Simple bonjour puis départ du client (RM3) → ABANDONNEE
        start("nirina", days=5).client_says("Bonjour", "greet", 0.99).greet().timeout(),
        # 5. FAQ paiement, au revoir, satisfaction moyenne
        start("soa", days=12)
        .client_says("Vous acceptez MVola ?", "ask_faq", 0.89)
        .bot(faq_answer("paiement-moyens"))
        .client_says("Ok merci, bonne journée", "goodbye", 0.88)
        .bot(GOODBYE_DAY)
        .close()
        .feedback(3),
        # 6. Demande d'un humain → résolue, en attente de l'évaluation (RESOLUE)
        start("soa", days=1)
        .client_says(
            "Je veux parler à un conseiller s'il vous plaît", "request_human", 0.96
        )
        .escalated()
        .assign(user("fanja"))
        .agent_says("Bonjour Soa, je suis Fanja. Que puis-je faire pour vous ?")
        .client_says(
            "Je voudrais changer l'adresse de livraison de ma commande CMD-10015.",
            "inform",
        )
        .agent_says(
            "C'est noté : je transmets la nouvelle adresse à notre équipe logistique, "
            "elle vous la confirmera."
        )
        .close(by_agent=True),
        # 7. Incompréhensions → escalade → client déçu
        start("lova", days=15)
        .client_says("ça marche pas votre site", "nlu_fallback", 0.31)
        .bot(REPHRASE)
        .client_says("RIEN NE MARCHE", "nlu_fallback", 0.22)
        .escalated()
        .assign(user("tiana"), after=600)
        .agent_says("Bonjour, je suis Tiana. Quel problème rencontrez-vous ?")
        .client_says("Le paiement par carte échoue à chaque fois.", "inform")
        .agent_says(
            "Je transmets au service technique. Vous pouvez payer par MVola en attendant."
        )
        .close(by_agent=True)
        .feedback(2),
        # 8. Question FAQ, puis le client part sans répondre (RM3) → ABANDONNEE
        start("toky", days=3)
        .client_says("Vous êtes ouverts le samedi ?", "ask_faq", 0.9)
        .bot(faq_answer("horaires-service-client"))
        .timeout(),
        # 9. Ancienne réclamation, agent aujourd'hui indisponible, compte depuis désactivé
        start("miora", days=20)
        .client_says(
            "Je suis très déçue du service, ma commande est très en retard",
            "complain",
        )
        .bot(SORRY)
        .escalated()
        .assign(user("mamy"), mode="manuel")
        .agent_says("Bonjour, je suis Mamy. Je regarde votre commande CMD-10009.")
        .agent_says(
            "Elle est livrée aujourd'hui, et les frais de livraison vous sont remboursés."
        )
        .close(by_agent=True)
        .feedback(1),
        # 10. Demande d'un humain pour un retour → très satisfait
        start("rova", days=4)
        .client_says(
            "Je veux retourner un article, un conseiller svp", "request_human", 0.93
        )
        .escalated()
        .assign(user("voahirana"))
        .agent_says(
            "Bonjour Rova, je suis Voahirana. Quel article souhaitez-vous retourner ?"
        )
        .client_says(
            "Le casque de la commande CMD-10002, il ne me plaît pas.", "inform"
        )
        .agent_says("C'est noté : un livreur passera le récupérer jeudi.")
        .close(by_agent=True)
        .feedback(5),
        # 11. Annulation demandée à un conseiller
        start("nirina", days=2)
        .client_says(
            "Je voudrais annuler ma commande, un agent svp", "request_human", 0.9
        )
        .escalated()
        .assign(user("fanja"))
        .agent_says(
            "Bonjour Nirina, je suis Fanja. Quelle commande voulez-vous annuler ?"
        )
        .client_says("Finalement je la garde, désolé !", "deny")
        .agent_says("Aucun souci, bonne journée !")
        .close(by_agent=True)
        .feedback(5),
        # 12. Réclamation de livraison en retard → fermée
        start("toky", days=18)
        .client_says(
            "Mon colis n'est jamais arrivé, c'est scandaleux", "complain", 0.86
        )
        .bot(SORRY)
        .escalated()
        .assign(user("mamy"))
        .agent_says("Bonjour Toky, je suis Mamy. Le livreur n'a pas pu vous joindre.")
        .agent_says("Une nouvelle livraison est prévue demain matin.")
        .close(by_agent=True)
        .feedback(3),
        # --- Conversations actives (une par client au plus, RM4) ---
        # 13. EN_COURS_BOT : suivi de commande avec le formulaire Rasa
        start("rova", minutes=6)
        .client_says("Où en est ma commande ?", "ask_order_status", 0.95)
        .bot(ASK_ORDER_ID)
        .client_says("CMD-10007", "inform", 0.98)
        .bot(order_status(db.get(Order, "CMD-10007"))),
        # 14. EN_COURS_AGENT : conversation prise en charge par Voahirana
        start("haja", minutes=9)
        .client_says("Je veux parler à un conseiller", "request_human", 0.97)
        .escalated()
        .assign(user("voahirana"), after=45)
        .agent_says("Bonjour Haja, je suis Voahirana. Je vous écoute.")
        .client_says(
            "Ma commande CMD-10023 est expédiée mais je n'ai pas de numéro de suivi.",
            "inform",
        ),
        # 15. EN_ATTENTE_AGENT : réclamation dans la file des escalades
        start("lova", minutes=4)
        .client_says(
            "Mon colis est très en retard, je suis furieux", "complain", 0.9
        )
        .bot(SORRY)
        .escalated(),
        # 16. CLARIFICATION : une incompréhension, le bot demande de reformuler
        start("toky", minutes=2).client_says("hmm", "nlu_fallback", 0.27).bot(REPHRASE),
        # 17. NOUVELLE : conversation tout juste ouverte, seul l'accueil est affiché
        start("nirina", minutes=1),
    ]
    db.flush()
    return [replay.conversation for replay in replays]

"""Messages d'une conversation et pipeline d'un message client (voir architecture.md, §2).

Pipeline d'un message du client :
1. enregistrement du message, publication de `message.received` ;
2. si un agent est attendu ou présent, le message lui est destiné : on s'arrête là ;
3. sinon, envoi à Rasa (réponses + intention/confiance lues dans le tracker) ;
4. publication de l'événement NLU : `nlu.understood`, `nlu.low_confidence` (RM1)
   ou `escalation.requested` (demande d'un humain, réclamation) ;
5. enregistrement des réponses du bot, une publication `message.sent` par réponse ;
6. intention `goodbye` : clôture de la conversation par le bot.

Les changements d'état sont appliqués par les abonnés du bus (tâche 2.7) ; après chaque
publication, la conversation est donc relue pour voir l'état à jour.
"""

from typing import Any

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import now
from app.core.security import create_orders_token
from app.domain.state_machine import ConversationState, state_machine
from app.events import Event, EventType
from app.models import Conversation, EscalationReason, Message, MessageSender, User
from app.services import conversation_service
from app.services.conversation_service import actor_role
from app.services.errors import ConflictError, ForbiddenError
from app.services.publishing import publish_event
from app.services.rasa_client import (
    BotReply,
    RasaClient,
    RasaResponse,
    RasaUnavailableError,
    sender_id_for,
)

# Dans ces états, le message du client va à l'agent : Rasa n'est pas appelé.
HUMAN_STATES = frozenset(
    {ConversationState.EN_ATTENTE_AGENT, ConversationState.EN_COURS_AGENT}
)

ESCALATION_INTENTS = {
    "request_human": EscalationReason.REQUEST_HUMAN,
    "complain": EscalationReason.COMPLAIN,
}
GOODBYE_INTENT = "goodbye"
GREETING_PAYLOAD = "/greet"

# Bouton « Parler à un conseiller » de l'interface : escalade directe, sans Rasa.
# C'est le recours quand l'assistant est indisponible (RM1, demande explicite).
REQUEST_HUMAN_PAYLOAD = "/request_human"
ESCALATED_MESSAGE = (
    "Je vous mets en relation avec un conseiller. Il verra tout notre échange : "
    "vous n'aurez pas à vous répéter."
)

RASA_DOWN_MESSAGE = (
    "Notre assistant est momentanément indisponible. "
    "Réessayez dans un instant, ou demandez à parler à un conseiller."
)
WAITING_MESSAGE = (
    "Votre demande est dans la file d'attente : le premier conseiller disponible "
    "vous répondra ici."
)


def save_message(
    db: Session,
    conversation: Conversation,
    sender: MessageSender,
    content: str,
    *,
    intent: str | None = None,
    confidence: float | None = None,
    buttons: list[dict[str, str]] | None = None,
) -> Message:
    """Enregistre un message et met à jour l'activité de la conversation (RM3)."""
    message = Message(
        conversation_id=conversation.id,
        sender=sender,
        content=content,
        intent=intent,
        confidence=confidence,
        buttons=buttons or None,
    )
    db.add(message)
    conversation.last_activity_at = now()
    db.commit()
    db.refresh(message)
    return message


async def publish(
    db: Session,
    conversation: Conversation,
    event_type: EventType,
    data: dict[str, Any],
    actor: User | None = None,
) -> None:
    """Publie un événement de la conversation ; son état est relu ensuite (abonnés)."""
    await publish_event(
        db,
        Event(
            type=event_type,
            conversation_id=conversation.id,
            actor_role=actor_role(actor),
            actor_id=actor.id if actor is not None else None,
            data=data,
        ),
    )


async def publish_sent(
    db: Session, conversation: Conversation, message: Message, actor: User | None
) -> None:
    data = {
        "message_id": message.id,
        "sender": message.sender.value,
        "content": message.content,
    }
    await publish(db, conversation, EventType.MESSAGE_SENT, data, actor)


async def save_bot_replies(
    db: Session, conversation: Conversation, replies: list[BotReply]
) -> list[Message]:
    messages = []
    for reply in replies:
        buttons = [{"title": b.title, "payload": b.payload} for b in reply.buttons]
        message = save_message(
            db, conversation, MessageSender.BOT, reply.text, buttons=buttons
        )
        await publish_sent(db, conversation, message, None)
        messages.append(message)
    return messages


async def send_system_message(
    db: Session, conversation: Conversation, text: str
) -> Message:
    message = save_message(db, conversation, MessageSender.SYSTEM, text)
    await publish_sent(db, conversation, message, None)
    return message


async def send_greeting(
    db: Session, conversation: Conversation, rasa: RasaClient
) -> list[Message]:
    """À l'ouverture : « /greet » pour afficher l'accueil et les boutons de thèmes.

    Le message n'est pas enregistré comme message du client. Si Rasa est indisponible,
    la conversation reste utilisable : le premier message du client réessaiera.
    """
    try:
        response = await rasa.process(sender_id_for(conversation.id), GREETING_PAYLOAD)
    except RasaUnavailableError:
        return []
    return await save_bot_replies(db, conversation, response.replies)


async def _publish_nlu(
    db: Session,
    conversation: Conversation,
    client_message: Message,
    response: RasaResponse,
) -> None:
    """Étape 4 : traduit l'analyse de Rasa en événement pour la machine à états (RM1)."""
    nlu = response.nlu
    client_message.intent = nlu.intent
    client_message.confidence = nlu.confidence

    reason = ESCALATION_INTENTS.get(nlu.intent or "")
    if reason is None and response.escalation_reason in ESCALATION_INTENTS.values():
        reason = EscalationReason(response.escalation_reason)

    if reason is not None:
        conversation.fallback_count = 0
        db.commit()
        data = {"reason": reason.value}
        await publish(db, conversation, EventType.ESCALATION_REQUESTED, data)
    elif nlu.is_low_confidence(settings.fallback_threshold):
        conversation.fallback_count += 1
        db.commit()
        data = {
            "intent": nlu.intent,
            "confidence": nlu.confidence,
            "fallback_count": conversation.fallback_count,
        }
        await publish(db, conversation, EventType.NLU_LOW_CONFIDENCE, data)
    else:
        conversation.fallback_count = (
            0  # RM1 : remis à zéro dès qu'un message est compris
        )
        db.commit()
        data = {"intent": nlu.intent, "confidence": nlu.confidence}
        await publish(db, conversation, EventType.NLU_UNDERSTOOD, data)


async def handle_client_message(
    db: Session,
    conversation: Conversation,
    client: User,
    content: str,
    rasa: RasaClient,
) -> list[Message]:
    """Pipeline complet d'un message du client ; renvoie les messages créés, dans l'ordre."""
    if conversation.client_id != client.id:
        raise ForbiddenError("Ce n'est pas votre conversation")
    state_machine.next_state(conversation.state, EventType.MESSAGE_RECEIVED)

    # 1. Message du client
    message = save_message(db, conversation, MessageSender.CLIENT, content)
    data = {"message_id": message.id, "content": message.content}
    await publish(db, conversation, EventType.MESSAGE_RECEIVED, data, client)
    created = [message]

    # 2. Un humain est attendu ou présent : pas de bot.
    if conversation.state in HUMAN_STATES:
        return created

    # 2 bis. Demande directe d'un conseiller (bouton de l'interface) : pas besoin de Rasa.
    if content.strip() == REQUEST_HUMAN_PAYLOAD:
        message.intent = "request_human"
        message.confidence = 1.0
        conversation.fallback_count = 0
        db.commit()
        data = {"reason": EscalationReason.REQUEST_HUMAN.value}
        await publish(db, conversation, EventType.ESCALATION_REQUESTED, data)
        created.append(
            save_message(db, conversation, MessageSender.BOT, ESCALATED_MESSAGE)
        )
        await publish_sent(db, conversation, created[-1], None)
        return created

    # 3. Rasa
    try:
        response = await rasa.process(
            sender_id_for(conversation.id),
            content,
            # Les actions de suivi de commande interrogent l'API au nom du client.
            metadata={"orders_token": create_orders_token(client.id)},
        )
    except RasaUnavailableError:
        created.append(await send_system_message(db, conversation, RASA_DOWN_MESSAGE))
        return created

    # 4. Événement NLU, 5. réponses du bot
    await _publish_nlu(db, conversation, message, response)
    replies = response.replies
    if conversation.state in HUMAN_STATES and response.escalation_reason is None:
        # Le backend a escaladé (RM1) sans que Rasa le fasse : son tracker, en mémoire,
        # est reparti de zéro (redémarrage de Rasa, conversation du seed). Sa réponse
        # (« reformulez… ») contredirait l'état : on annonce la mise en relation.
        replies = [BotReply(text=ESCALATED_MESSAGE)]
    created += await save_bot_replies(db, conversation, replies)

    # 6. « Au revoir » : le bot clôture si l'état le permet (pas en cours d'escalade).
    if response.nlu.intent == GOODBYE_INTENT and state_machine.can_transition(
        conversation.state, EventType.CONVERSATION_CLOSED
    ):
        await conversation_service.close(db, conversation, actor=None)
        db.refresh(conversation)
    elif conversation.state is ConversationState.EN_ATTENTE_AGENT and not replies:
        created.append(await send_system_message(db, conversation, WAITING_MESSAGE))
    return created


async def post_agent_message(
    db: Session, conversation: Conversation, agent: User, content: str
) -> Message:
    """Réponse de l'agent affecté, possible uniquement en EN_COURS_AGENT."""
    if conversation.agent_id != agent.id:
        raise ForbiddenError(
            "Seul l'agent affecté peut répondre dans cette conversation"
        )
    if conversation.state is not ConversationState.EN_COURS_AGENT:
        raise ConflictError("La conversation n'est pas prise en charge par un agent")

    message = save_message(db, conversation, MessageSender.AGENT, content)
    await publish_sent(db, conversation, message, agent)
    return message

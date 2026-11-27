"""Messages d'une conversation : message du client, réponse de l'agent.

La tâche 2.5 complète `handle_client_message` avec l'appel à Rasa (pipeline complet).
"""

from sqlalchemy.orm import Session

from app.core.database import now
from app.domain.state_machine import ConversationState, state_machine
from app.events import ActorRole, Event, EventType, event_bus
from app.models import Conversation, Message, MessageSender, User
from app.services.conversation_service import actor_role
from app.services.errors import ConflictError, ForbiddenError


def save_message(
    db: Session,
    conversation: Conversation,
    sender: MessageSender,
    content: str,
    *,
    intent: str | None = None,
    confidence: float | None = None,
) -> Message:
    """Enregistre un message et met à jour l'activité de la conversation (RM3)."""
    message = Message(
        conversation_id=conversation.id,
        sender=sender,
        content=content,
        intent=intent,
        confidence=confidence,
    )
    db.add(message)
    conversation.last_activity_at = now()
    db.commit()
    db.refresh(message)
    return message


async def publish_sent(
    conversation: Conversation, message: Message, actor: User | None
) -> None:
    await event_bus.publish(
        Event(
            type=EventType.MESSAGE_SENT,
            conversation_id=conversation.id,
            actor_role=actor_role(actor),
            actor_id=actor.id if actor is not None else None,
            data={
                "message_id": message.id,
                "sender": message.sender.value,
                "content": message.content,
            },
        )
    )


async def handle_client_message(
    db: Session, conversation: Conversation, client: User, content: str
) -> list[Message]:
    """Enregistre le message du client et publie `message.received`.

    Renvoie les messages créés (pour l'instant le seul message du client).
    """
    if conversation.client_id != client.id:
        raise ForbiddenError("Ce n'est pas votre conversation")
    state_machine.next_state(conversation.state, EventType.MESSAGE_RECEIVED)

    message = save_message(db, conversation, MessageSender.CLIENT, content)
    await event_bus.publish(
        Event(
            type=EventType.MESSAGE_RECEIVED,
            conversation_id=conversation.id,
            actor_role=ActorRole.CLIENT,
            actor_id=client.id,
            data={"message_id": message.id, "content": message.content},
        )
    )
    return [message]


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
    await publish_sent(conversation, message, agent)
    return message

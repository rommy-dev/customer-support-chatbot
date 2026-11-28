"""Historique des conversations du client (tâche 3.3d)."""

from collections.abc import Callable

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.domain.state_machine import ConversationState
from app.models import Conversation, Message, MessageSender, User, UserRole
from tests.conftest import auth_headers


def test_history_lists_own_conversations_with_their_first_question(
    client: TestClient, make_user: Callable[..., User], db: Session
) -> None:
    customer, other = make_user(UserRole.CLIENT), make_user(UserRole.CLIENT)
    old = Conversation(client_id=customer.id, state=ConversationState.FERMEE)
    current = Conversation(client_id=customer.id, state=ConversationState.NOUVELLE)
    foreign = Conversation(client_id=other.id, state=ConversationState.FERMEE)
    db.add_all([old, current, foreign])
    db.flush()
    for sender, content in [
        (MessageSender.BOT, "Bonjour"),
        (MessageSender.CLIENT, '/ask_faq{"faq_topic": "retour"}'),
        (MessageSender.CLIENT, "Comment retourner un article ?"),
        (MessageSender.CLIENT, "Merci"),
    ]:
        db.add(Message(conversation_id=old.id, sender=sender, content=content))
    db.commit()
    headers = auth_headers(customer)

    listed = client.get("/api/conversations", headers=headers).json()

    previews = {item["id"]: item["preview"] for item in listed}
    assert previews == {old.id: "Comment retourner un article ?", current.id: None}
    assert (
        client.get(f"/api/conversations/{foreign.id}", headers=headers).status_code
        == 403
    )

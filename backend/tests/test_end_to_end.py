"""Scénario complet (tâche 3.4) : client → bot → escalade → conseiller → clôture → avis.

L'API REST, les abonnés réels du bus et le WebSocket sont utilisés ensemble ; seul Rasa
est simulé.
"""

from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient

from app.models import User, UserRole
from tests.conftest import FakeRasa, auth_headers
from tests.test_websocket import drain, types, ws_url


@pytest.mark.usefixtures("live_bus")
def test_full_support_scenario(
    client: TestClient, make_user: Callable[..., User], fake_rasa: FakeRasa
) -> None:
    customer = make_user(UserRole.CLIENT)
    agent = make_user(UserRole.AGENT, is_available=True)
    admin = make_user(UserRole.ADMIN)
    as_customer, as_agent = auth_headers(customer), auth_headers(agent)

    conversation_id = client.post("/api/conversations", headers=as_customer).json()[
        "id"
    ]
    url = f"/api/conversations/{conversation_id}"

    def say(headers: dict[str, str], content: str) -> None:
        response = client.post(
            f"{url}/messages", headers=headers, json={"content": content}
        )
        assert response.status_code == 201

    with client.websocket_connect(ws_url(customer)) as customer_ws:
        customer_ws.receive_json()  # connection.ready
        fake_rasa.reply("Livraison sous 48 h.", intent="ask_faq")
        say(as_customer, "Quels sont les délais ?")
        fake_rasa.reply("Désolé.", intent="complain", escalation_reason="complain")
        say(as_customer, "Mon colis est cassé !")
        say(as_agent, "Bonjour, je regarde votre commande.")
        assert client.post(f"{url}/close", headers=as_agent).status_code == 200
        received = drain(customer_ws)

    assert {
        "message.received",
        "message.sent",
        "agent.assigned",
        "conversation.closed",
    } <= set(types(received))
    rated = client.post(
        f"{url}/feedback", headers=as_customer, json={"satisfaction": 5}
    )
    assert rated.json()["state"] == "FERMEE"
    assert rated.json()["agent"]["id"] == agent.id

    # RM5 : le journal raconte tout, avec l'auteur de chaque événement.
    journal = client.get(
        f"/api/admin/conversations/{conversation_id}/events",
        headers=auth_headers(admin),
    ).json()
    states = [
        event["payload"]["to"]
        for event in journal
        if event["type"] == "conversation.state_changed"
    ]
    assert states == [
        "NOUVELLE",
        "EN_COURS_BOT",
        "EN_ATTENTE_AGENT",
        "EN_COURS_AGENT",
        "RESOLUE",
        "FERMEE",
    ]
    closed = next(event for event in journal if event["type"] == "conversation.closed")
    assert (closed["actor_role"], closed["actor"]["id"]) == ("agent", agent.id)
    stats = client.get("/api/admin/stats", headers=auth_headers(admin)).json()
    assert stats["escalation_rate"] == 1.0
    assert stats["average_satisfaction"] == 5

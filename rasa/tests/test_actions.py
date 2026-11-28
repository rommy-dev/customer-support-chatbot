"""Tests Pytest des actions personnalisées (sans serveur Rasa ni serveur d'actions)."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

import pytest
import yaml
from rasa_sdk import Tracker
from rasa_sdk.executor import CollectingDispatcher

from actions.escalation import (
    ActionEscalate,
    ActionHandleFallback,
    REASON_COMPLAINT,
    REASON_LOW_CONFIDENCE,
    REASON_REQUEST_HUMAN,
    consecutive_fallbacks,
)
from actions.faq import ActionAnswerFaq, faq_path, load_knowledge_base, tokenize
from actions.session import ActionSessionStart

RASA_DIR = Path(__file__).resolve().parents[1]


# ── Outils ────────────────────────────────────────────────────────────────


def user_event(text: str, intent: str, entities: Optional[List[Dict]] = None) -> Dict:
    return {
        "event": "user",
        "text": text,
        "parse_data": {
            "text": text,
            "intent": {"name": intent, "confidence": 0.9},
            "entities": entities or [],
        },
    }


def make_tracker(
    text: str,
    intent: str,
    entities: Optional[List[Dict]] = None,
    history: Optional[List[Dict]] = None,
    active_loop: Optional[Dict[str, Any]] = None,
) -> Tracker:
    """Tracker dont le dernier message est `text`, précédé de `history`."""
    latest = user_event(text, intent, entities)
    return Tracker(
        sender_id="test",
        slots={"escalated": False, "fallback_count": 0.0},
        latest_message=latest["parse_data"],
        events=(history or []) + [latest],
        paused=False,
        followup_action=None,
        active_loop=active_loop or {},
        latest_action_name="action_listen",
    )


def topic_entity(value: str) -> Dict:
    return {"entity": "faq_topic", "value": value}


def slot_events(events: List[Dict]) -> Dict[str, Any]:
    return {e["name"]: e["value"] for e in events if e["event"] == "slot"}


def run(action, tracker: Tracker):
    dispatcher = CollectingDispatcher()
    events = action.run(dispatcher, tracker, domain={})
    return dispatcher.messages, events


# ── Base de connaissances ─────────────────────────────────────────────────


def test_knowledge_base_has_six_topics_and_at_least_twenty_entries():
    kb = load_knowledge_base()
    assert set(kb.topics) == {"livraison", "commande", "retour", "paiement", "compte", "horaires"}
    assert len(kb.entries) >= 20
    assert {entry.topic for entry in kb.entries} == set(kb.topics)


def test_faq_topics_match_domain_slot_and_synonyms():
    kb = load_knowledge_base()
    domain = yaml.safe_load((RASA_DIR / "domain.yml").read_text(encoding="utf-8"))
    assert set(domain["slots"]["faq_topic"]["values"]) == set(kb.topics)

    lookups = yaml.safe_load(
        (RASA_DIR / "data" / "lookups" / "faq_topics.yml").read_text(encoding="utf-8")
    )
    synonyms = {block["synonym"] for block in lookups["nlu"] if "synonym" in block}
    assert synonyms == set(kb.topics)


def test_faq_path_relative_to_repo_root(monkeypatch):
    monkeypatch.setenv("FAQ_PATH", "knowledge_base/faq.json")
    assert faq_path() == RASA_DIR.parent / "knowledge_base" / "faq.json"


def test_tokenize_ignores_case_accents_punctuation_and_plural():
    assert tokenize("Quels DÉLAIS de livraison ?") == ["quel", "delai", "de", "livraison"]


@pytest.mark.parametrize(
    ("message", "topic", "expected_id"),
    [
        ("Quels sont les délais de livraison ?", None, "livraison-delais"),
        ("combien coûte la livraison", "livraison", "livraison-frais"),
        ("vous prenez mvola ?", "paiement", "paiement-moyens"),
        ("j'ai oublié mon mot de passe", "compte", "compte-mot-de-passe"),
        ("Comment annuler ma commande ?", "commande", "commande-annuler"),
        ("Quand serai-je remboursé ?", "retour", "retour-remboursement"),
        ("Quels sont vos horaires ?", "horaires", "horaires-service-client"),
        ("le retour est gratuit ?", "retour", "retour-frais"),
    ],
)
def test_search_finds_the_right_entry(message, topic, expected_id):
    entry = load_knowledge_base().search(message, topic)
    assert entry is not None
    assert entry.id == expected_id


def test_every_question_button_answers_its_own_entry():
    """Un bouton de question renvoie la question de référence : elle doit désigner son entrée,
    même si une entrée voisine du thème a plus de mots-clés en commun (ex. « Mobile Money »)."""
    kb = load_knowledge_base()
    for entry in kb.entries:
        for question in entry.questions:
            found = kb.search(question, entry.topic)
            assert found is not None and found.id == entry.id, question


@pytest.mark.parametrize(
    ("message", "topic"),
    [("azerty uiop", None), ("Livraison", "livraison"), ("une question sur la livraison", "livraison")],
)
def test_search_returns_nothing_for_vague_messages(message, topic):
    assert load_knowledge_base().search(message, topic) is None


# ── action_answer_faq ─────────────────────────────────────────────────────


def test_answer_faq_sends_the_answer_and_resets_fallback_count():
    tracker = make_tracker("vous prenez mvola ?", "ask_faq", [topic_entity("paiement")])
    messages, events = run(ActionAnswerFaq(), tracker)

    assert "MVola" in messages[0]["text"]
    assert slot_events(events) == {"fallback_count": 0.0, "faq_topic": "paiement"}


def test_answer_faq_topic_button_lists_the_topic_questions():
    tracker = make_tracker('/ask_faq{"faq_topic": "retour"}', "ask_faq", [topic_entity("retour")])
    messages, _ = run(ActionAnswerFaq(), tracker)

    kb = load_knowledge_base()
    expected = [entry.questions[0] for entry in kb.entries_for("retour")]
    assert "Retour" in messages[0]["text"]
    assert [button["payload"] for button in messages[0]["buttons"]] == expected


def test_answer_faq_without_match_offers_topics_and_an_agent():
    tracker = make_tracker("blablabla", "ask_faq")
    messages, events = run(ActionAnswerFaq(), tracker)

    payloads = [button["payload"] for button in messages[0]["buttons"]]
    assert "/request_human" in payloads
    assert len(payloads) == 7  # 6 thèmes + conseiller
    assert "faq_topic" not in slot_events(events)


# ── action_handle_fallback (RM1) ──────────────────────────────────────────


def test_first_fallback_asks_to_rephrase():
    tracker = make_tracker("hmm", "nlu_fallback")
    messages, events = run(ActionHandleFallback(), tracker)

    assert messages[0]["response"] == "utter_ask_rephrase"
    assert slot_events(events) == {"fallback_count": 1.0}


def test_second_consecutive_fallback_escalates_and_pauses_the_bot():
    history = [user_event("azerty", "nlu_fallback"), {"event": "bot", "text": "Reformulez"}]
    tracker = make_tracker("qsdf", "nlu_fallback", history=history)
    messages, events = run(ActionHandleFallback(), tracker)

    assert messages[0]["response"] == "utter_escalated"
    assert messages[1]["custom"] == {"type": "escalation", "reason": REASON_LOW_CONFIDENCE}
    assert slot_events(events) == {"escalated": True, "fallback_count": 0.0}
    assert any(e["event"] == "pause" for e in events)


def test_understood_message_resets_the_fallback_streak():
    history = [user_event("azerty", "nlu_fallback"), user_event("Bonjour", "greet")]
    tracker = make_tracker("qsdf", "nlu_fallback", history=history)

    assert consecutive_fallbacks(tracker) == 1
    messages, _ = run(ActionHandleFallback(), tracker)
    assert messages[0]["response"] == "utter_ask_rephrase"


def test_fallback_escalation_during_the_order_form_closes_the_form():
    history = [user_event("azerty", "nlu_fallback")]
    tracker = make_tracker(
        "qsdf", "nlu_fallback", history=history, active_loop={"name": "order_status_form"}
    )
    _, events = run(ActionHandleFallback(), tracker)

    assert any(e["event"] == "active_loop" and e["name"] is None for e in events)
    assert slot_events(events)["requested_slot"] is None


# ── action_escalate ───────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("intent", "reason"),
    [("request_human", REASON_REQUEST_HUMAN), ("complain", REASON_COMPLAINT)],
)
def test_escalate_sends_the_reason_and_pauses_the_bot(intent, reason):
    tracker = make_tracker("message", intent)
    messages, events = run(ActionEscalate(), tracker)

    assert messages[0]["response"] == "utter_escalated"
    assert messages[1]["custom"] == {"type": "escalation", "reason": reason}
    assert slot_events(events)["escalated"] is True
    assert any(e["event"] == "pause" for e in events)


# ── action_session_start ──────────────────────────────────────────────────


def test_session_start_resets_slots_and_waits_for_the_user():
    tracker = make_tracker("", "session_start")
    messages, events = run(ActionSessionStart(), tracker)

    assert messages == []
    assert events[0]["event"] == "session_started"
    assert slot_events(events) == {"escalated": False, "fallback_count": 0.0}
    assert events[-1]["event"] == "action"
    assert events[-1]["name"] == "action_listen"

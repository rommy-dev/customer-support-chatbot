"""Détection du charabia (composant UnknownWordsFallback)."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from rasa.shared.nlu.training_data.loading import load_data
from rasa.shared.nlu.training_data.message import Message

from actions.faq import load_knowledge_base
from components.unknown_words import UnknownWordsFallback, build_vocabulary, is_gibberish

RASA_DIR = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def vocabulary():
    data = load_data(str(RASA_DIR / "data" / "nlu.yml"))
    return build_vocabulary(example.get("text") for example in data.intent_examples)


@pytest.mark.parametrize(
    "text", ["xqzt brrr", "plouf zzz kkk", "azerty", "qsdfghjk", "bidule chouette"]
)
def test_gibberish_is_detected(vocabulary, text):
    assert is_gibberish(text, vocabulary, 0.8)


@pytest.mark.parametrize(
    "text",
    [
        "oui",
        "ok",
        "mrc",
        "livrason",  # faute de frappe
        "je veu un remboursemnt",
        "vous vendez des frigos ?",  # inconnu en partie : au classifieur de décider
        "CMD-10007",
        "rakoto@exemple.mg",
        '/ask_faq{"faq_topic": "retour"}',
        "??",
    ],
)
def test_real_messages_are_kept(vocabulary, text):
    assert not is_gibberish(text, vocabulary, 0.8)


def test_no_faq_question_is_rejected(vocabulary):
    questions = [q for entry in load_knowledge_base().entries for q in entry.questions]

    assert [q for q in questions if is_gibberish(q, vocabulary, 0.8)] == []


def test_component_turns_gibberish_into_nlu_fallback():
    component = UnknownWordsFallback({"similarity": 0.8}, None, None, {"livraison"})
    unclear, clear = (
        Message({"text": text, "intent": {"name": "affirm", "confidence": 0.9}})
        for text in ("qsdfghjk", "livraison")
    )

    component.process([unclear, clear])

    assert unclear.get("intent")["name"] == "nlu_fallback"
    assert [r["name"] for r in unclear.get("intent_ranking")] == ["nlu_fallback"]
    assert clear.get("intent")["name"] == "affirm"


def test_pipeline_runs_the_component_after_the_fallback_classifier():
    config = yaml.safe_load((RASA_DIR / "config.yml").read_text(encoding="utf-8"))
    names = [step["name"] for step in config["pipeline"]]

    assert names.index("components.unknown_words.UnknownWordsFallback") > names.index(
        "FallbackClassifier"
    )

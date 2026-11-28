"""Réponse aux questions fréquentes à partir de knowledge_base/faq.json.

La recherche est volontairement simple et explicable (pas de modèle) :
1. le texte est normalisé (minuscules, sans accents ni ponctuation, pluriel en -s/-x retiré) ;
2. si Rasa a extrait un thème (entité faq_topic), seules les entrées de ce thème sont comparées ;
3. chaque entrée reçoit un score = mots-clés trouvés + 2 × part des mots de la question
   la plus proche présents dans le message ;
4. une question posée mot pour mot (bouton de question) désigne directement son entrée ;
5. sinon la meilleure entrée est retenue si son score atteint MIN_SCORE, sinon le bot
   propose les questions du thème (ou les thèmes) en boutons.
"""

from __future__ import annotations

import json
import os
import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional, Text

from rasa_sdk import Action, Tracker
from rasa_sdk.events import EventType, SlotSet
from rasa_sdk.executor import CollectingDispatcher

# rasa/actions/faq.py → racine du dépôt
REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_FAQ_PATH = REPO_ROOT / "knowledge_base" / "faq.json"

# Score minimal pour répondre directement. Un message réduit au nom du thème
# (« Livraison », « une question sur la livraison ») obtient 1,0 : il reçoit la liste
# des questions du thème plutôt qu'une réponse au hasard.
MIN_SCORE = 1.5

# Mots vides ignorés dans la comparaison avec les questions (forme normalisée, sans accents).
STOPWORDS = frozenset(
    """
    a ai as au aux avec c ca ce ces cet cette comment d dans de des du e elle en est et
    etre faire fait il ils j je l la le les leur lui m ma mais me mes mon n ne nos notre
    nous on ou par pas peut peux pour puis qu que quel quelle quelles quels qui quoi s sa
    se ses si son sont sur t ta te tes ton tu un une vos votre vous y bonjour svp merci
    """.split()
)


def _strip_accents(text: Text) -> Text:
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def _stem(token: Text) -> Text:
    """Racinisation minimale : « délais » et « délai » donnent la même forme."""
    if len(token) > 3 and token[-1] in "sx":
        return token[:-1]
    return token


def tokenize(text: Text) -> List[Text]:
    """Minuscules, sans accents, ponctuation remplacée par des espaces, mots racinisés."""
    cleaned = re.sub(r"[^a-z0-9]+", " ", _strip_accents(text.lower()))
    return [_stem(token) for token in cleaned.split()]


def content_tokens(text: Text) -> set[Text]:
    return {token for token in tokenize(text) if token not in STOPWORDS}


@dataclass(frozen=True)
class FaqEntry:
    id: Text
    topic: Text
    questions: List[Text]
    answer: Text
    keywords: List[Text]

    def score(self, message: Text) -> float:
        padded = f" {' '.join(tokenize(message))} "
        # Un mot-clé compte une seule fois même s'il existe au singulier et au pluriel.
        keyword_forms = {" ".join(tokenize(keyword)) for keyword in self.keywords}
        keyword_hits = sum(1 for form in keyword_forms if form and f" {form} " in padded)

        words = content_tokens(message)
        best_overlap = 0.0
        for question in self.questions:
            question_words = content_tokens(question)
            if question_words:
                overlap = len(words & question_words) / len(question_words)
                best_overlap = max(best_overlap, overlap)

        return keyword_hits + 2 * best_overlap

    def asks_exactly(self, message: Text) -> bool:
        """Vrai si le message est l'une des questions de l'entrée (aux accents et à la casse près).

        C'est le cas des boutons de questions : ils renvoient la question de référence.
        """
        target = tokenize(message)
        return bool(target) and any(tokenize(question) == target for question in self.questions)


@dataclass(frozen=True)
class KnowledgeBase:
    topics: Dict[Text, Text]
    entries: List[FaqEntry]

    def entries_for(self, topic: Optional[Text]) -> List[FaqEntry]:
        if topic in self.topics:
            return [entry for entry in self.entries if entry.topic == topic]
        return list(self.entries)

    def search(self, message: Text, topic: Optional[Text] = None) -> Optional[FaqEntry]:
        """Meilleure entrée pour ce message, ou None si aucune n'est assez proche.

        Une question posée mot pour mot l'emporte toujours sur le score : sans cela,
        une entrée voisine riche en mots-clés (« mobile money ») répondrait à la place.
        """
        candidates = self.entries_for(topic)
        for entry in candidates:
            if entry.asks_exactly(message):
                return entry
        best_entry, best_score = None, 0.0
        for entry in candidates:
            score = entry.score(message)
            if score > best_score:
                best_entry, best_score = entry, score
        return best_entry if best_score >= MIN_SCORE else None


def faq_path() -> Path:
    """FAQ_PATH (absolu, ou relatif à la racine du dépôt), sinon knowledge_base/faq.json."""
    configured = os.getenv("FAQ_PATH")
    if not configured:
        return DEFAULT_FAQ_PATH
    path = Path(configured)
    return path if path.is_absolute() else REPO_ROOT / path


@lru_cache(maxsize=4)
def load_knowledge_base(path: Optional[Path] = None) -> KnowledgeBase:
    """Lit faq.json une seule fois par chemin (le fichier est relu au redémarrage du serveur)."""
    with open(path or faq_path(), encoding="utf-8") as file:
        data = json.load(file)
    entries = [
        FaqEntry(
            id=raw["id"],
            topic=raw["topic"],
            questions=raw["questions"],
            answer=raw["answer"],
            keywords=raw["keywords"],
        )
        for raw in data["entries"]
    ]
    return KnowledgeBase(topics=data["topics"], entries=entries)


def topic_buttons(kb: KnowledgeBase) -> List[Dict[Text, Text]]:
    """Un bouton par thème, plus l'accès direct à un conseiller."""
    buttons = [
        {"title": label, "payload": f'/ask_faq{{"faq_topic": "{topic}"}}'}
        for topic, label in kb.topics.items()
    ]
    buttons.append({"title": "Parler à un conseiller", "payload": "/request_human"})
    return buttons


def question_buttons(kb: KnowledgeBase, topic: Text) -> List[Dict[Text, Text]]:
    """Les questions de référence du thème : un clic renvoie la question comme message."""
    return [
        {"title": entry.questions[0], "payload": entry.questions[0]}
        for entry in kb.entries_for(topic)
    ]


def latest_topic(tracker: Tracker, kb: KnowledgeBase) -> Optional[Text]:
    """Thème extrait du dernier message (déjà ramené à sa valeur canonique par les synonymes)."""
    for value in tracker.get_latest_entity_values("faq_topic"):
        if value in kb.topics:
            return value
    return None


class ActionAnswerFaq(Action):
    def name(self) -> Text:
        return "action_answer_faq"

    def run(
        self,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> List[EventType]:
        kb = load_knowledge_base()
        text = tracker.latest_message.get("text") or ""
        topic = latest_topic(tracker, kb)

        # Clic sur un bouton de thème (« /ask_faq{...} ») : rien à chercher dans le texte.
        entry = None if text.startswith("/") else kb.search(text, topic)

        # Message compris : le compteur d'incompréhensions repart à zéro (RM1).
        events: List[EventType] = [SlotSet("fallback_count", 0.0)]

        if entry is not None:
            dispatcher.utter_message(text=entry.answer)
            events.append(SlotSet("faq_topic", entry.topic))
        elif topic is not None:
            dispatcher.utter_message(
                text=f"Voici les questions fréquentes sur le thème « {kb.topics[topic]} » :",
                buttons=question_buttons(kb, topic),
            )
            events.append(SlotSet("faq_topic", topic))
        else:
            dispatcher.utter_message(
                text=(
                    "Je n'ai pas trouvé de réponse à cette question dans notre FAQ. "
                    "Choisissez un thème ou demandez un conseiller."
                ),
                buttons=topic_buttons(kb),
            )
        return events

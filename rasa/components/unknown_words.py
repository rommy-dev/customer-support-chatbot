"""Charabia : un message sans aucun mot connu devient `nlu_fallback` (RM1).

DIET classe `qsdfghjk` avec assurance dans une intention, et FallbackClassifier, qui ne
regarde que la confiance, ne le voit pas. Ce composant, placé après lui, regarde les
mots : si **aucun** mot significatif du message ne figure dans le vocabulaire
d'entraînement, même à une faute de frappe près, le message n'est pas compris.
"""

from __future__ import annotations

import difflib
import json
from typing import Any, Dict, Iterable, List, Optional, Set, Text

from rasa.engine.graph import ExecutionContext, GraphComponent
from rasa.engine.recipes.default_recipe import DefaultV1Recipe
from rasa.engine.storage.resource import Resource
from rasa.engine.storage.storage import ModelStorage
from rasa.shared.nlu.training_data.message import Message
from rasa.shared.nlu.training_data.training_data import TrainingData

from actions.faq import content_tokens  # même normalisation que la recherche FAQ

FALLBACK_INTENT = "nlu_fallback"
VOCABULARY_FILE = "vocabulary.json"
# En dessous de 4 lettres, deux mots « proches » n'ont souvent rien à voir.
MIN_FUZZY_LENGTH = 4


def is_gibberish(text: Text, vocabulary: Set[Text], similarity: float) -> bool:
    # Boutons (« /ask_faq{...} »), numéros de commande et emails : jamais du charabia.
    if text.startswith("/") or "@" in text or any(char.isdigit() for char in text):
        return False
    words = content_tokens(text)
    if not words:  # uniquement des mots vides (« ça », « oui ») : au classifieur de décider
        return False
    return not any(
        word in vocabulary
        or (
            len(word) >= MIN_FUZZY_LENGTH
            and difflib.get_close_matches(word, vocabulary, n=1, cutoff=similarity)
        )
        for word in words
    )


def build_vocabulary(texts: Iterable[Text]) -> Set[Text]:
    vocabulary: Set[Text] = set()
    for text in texts:
        vocabulary |= content_tokens(text)
    return vocabulary


@DefaultV1Recipe.register(DefaultV1Recipe.ComponentType.INTENT_CLASSIFIER, is_trainable=True)
class UnknownWordsFallback(GraphComponent):
    @staticmethod
    def get_default_config() -> Dict[Text, Any]:
        # Ressemblance minimale (difflib) pour accepter une faute de frappe.
        return {"similarity": 0.8}

    def __init__(
        self,
        config: Dict[Text, Any],
        model_storage: ModelStorage,
        resource: Resource,
        vocabulary: Optional[Set[Text]] = None,
    ) -> None:
        self.similarity = config["similarity"]
        self._storage = model_storage
        self._resource = resource
        self.vocabulary = vocabulary or set()

    @classmethod
    def create(
        cls,
        config: Dict[Text, Any],
        model_storage: ModelStorage,
        resource: Resource,
        execution_context: ExecutionContext,
    ) -> UnknownWordsFallback:
        return cls(config, model_storage, resource)

    def train(self, training_data: TrainingData) -> Resource:
        texts = [example.get("text") or "" for example in training_data.intent_examples]
        texts += list(training_data.entity_synonyms)
        texts += [
            element
            for table in training_data.lookup_tables
            for element in table["elements"]
        ]
        self.vocabulary = build_vocabulary(texts)
        with self._storage.write_to(self._resource) as directory:
            (directory / VOCABULARY_FILE).write_text(
                json.dumps(sorted(self.vocabulary)), encoding="utf-8"
            )
        return self._resource

    @classmethod
    def load(
        cls,
        config: Dict[Text, Any],
        model_storage: ModelStorage,
        resource: Resource,
        execution_context: ExecutionContext,
        **kwargs: Any,
    ) -> UnknownWordsFallback:
        with model_storage.read_from(resource) as directory:
            words = json.loads((directory / VOCABULARY_FILE).read_text(encoding="utf-8"))
        return cls(config, model_storage, resource, set(words))

    def process(self, messages: List[Message]) -> List[Message]:
        for message in messages:
            if is_gibberish(message.get("text") or "", self.vocabulary, self.similarity):
                fallback = {"name": FALLBACK_INTENT, "confidence": 1.0}
                message.set("intent", fallback, add_to_output=True)
                # Aucune autre intention dans le classement : le backend voit une confiance nulle.
                message.set("intent_ranking", [dict(fallback)], add_to_output=True)
                message.set("entities", [], add_to_output=True)
        return messages

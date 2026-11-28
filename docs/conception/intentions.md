# Catalogue des intentions

**Projet 8 – Chatbot d'assistance client événementiel**

Première version, qui servira de base à `rasa/data/nlu.yml` et `rasa/domain.yml` (tâches 1.8 à 1.11). Langue : **français**. Objectif : **10 à 15 exemples d'entraînement** par intention (au moins 30 pour `ask_faq`, qui couvre 6 thèmes). Après la mesure de la tâche 3.5, les intentions faibles ont été portées à 24-35 exemples (voir `docs/tests/test-rasa.md`).

## 1. Intentions

| Intention | Le client veut… | Exemples | Entités | Réponse du bot | Événement backend |
|---|---|---|---|---|---|
| `greet` | dire bonjour | « Bonjour », « Salut », « Bonsoir, j'ai une question » | — | `utter_greet` + boutons de thèmes | — |
| `goodbye` | terminer l'échange | « Au revoir », « Bonne journée », « C'est tout, merci » | — | `utter_goodbye` | `conversation.closed` |
| `thank` | remercier | « Merci », « Merci beaucoup », « Super, merci pour l'info » | — | `utter_you_are_welcome` | — |
| `affirm` | dire oui | « Oui », « D'accord », « Exactement » | — | Selon le contexte (formulaire, confirmation) | — |
| `deny` | dire non | « Non », « Pas du tout », « Non merci » | — | Selon le contexte | — |
| `ask_faq` | poser une question couverte par la FAQ | « Quels sont les délais de livraison ? », « Comment retourner un article ? », « Vous acceptez Mobile Money ? » | `faq_topic` | `action_answer_faq` | — |
| `ask_order_status` | suivre une commande | « Où en est ma commande ? », « Je veux suivre la commande CMD-10234 », « Mon colis n'est pas arrivé » | `order_id` | `order_status_form` puis `action_order_status` | — |
| `inform` | donner une information demandée | « CMD-10234 », « C'est la commande CMD-10007 », « mon email est rakoto@example.com » | `order_id`, `email` | Remplit le slot du formulaire actif | — |
| `request_human` | parler à un conseiller | « Je veux parler à un humain », « Passez-moi un conseiller », « Un agent svp » | — | `action_escalate` | `escalation.requested` |
| `complain` | exprimer un mécontentement | « C'est inadmissible », « Mon colis est arrivé cassé », « Je suis très déçu du service » | — | `utter_sorry` + `action_escalate` | `escalation.requested` |
| `out_of_scope` | parler d'autre chose | « Quel temps fait-il ? », « Raconte-moi une blague », « Qui a gagné le match ? » | — | `utter_out_of_scope` | — |
| `nlu_fallback` | *(intention système)* message non compris : confiance < 0,4, deux intentions trop proches (écart < 0,1), ou aucun mot connu | « hmm », « azerty », phrases ambiguës | — | `action_handle_fallback` | `nlu.low_confidence` |

Pour toutes les intentions sauf `nlu_fallback`, le backend publie `nlu.understood` après la réponse de Rasa (voir [evenements.md](evenements.md)).

## 2. Entités

| Entité | Extraction | Valeurs / format | Exemple |
|---|---|---|---|
| `order_id` | Regex | `CMD-\d{5}` | `CMD-10234` |
| `email` | Regex | `[\w.+-]+@[\w-]+\.[\w.]+` | `rakoto@example.com` |
| `faq_topic` | Table de correspondance (*lookup*) + synonymes | `livraison`, `commande`, `retour`, `paiement`, `compte`, `horaires` | « colis » → `livraison`, « remboursement » → `retour`, « MVola » → `paiement` |

Les 6 valeurs de `faq_topic` correspondent aux 6 thèmes du [domaine métier](domaine-metier.md) et au champ `topic` de `knowledge_base/faq.json`.

## 3. Slots

| Slot | Type | Rempli par | Usage |
|---|---|---|---|
| `order_id` | text | entité `order_id`, formulaire | Suivi de commande |
| `email` | text | entité `email` | Réservé (identification future) |
| `faq_topic` | categorical | entité `faq_topic`, boutons | Filtre la recherche dans `faq.json` |
| `fallback_count` | float | `action_handle_fallback` | RM1 : 1re fois → reformulation, 2e fois → escalade |
| `escalated` | bool | `action_escalate`, `action_handle_fallback` | Le bot cesse de répondre une fois l'escalade faite |

## 4. Réponses et actions

| Nom | Type | Rôle |
|---|---|---|
| `utter_greet` | réponse | Accueil + boutons des 6 thèmes. Le bouton « Commande » y lance directement le suivi (`/ask_order_status`), la demande la plus fréquente ; dans la liste de thèmes qu'`action_answer_faq` propose quand elle ne trouve rien, « Commande » affiche les questions FAQ du thème (modifier, annuler, numéro…). |
| `utter_goodbye` | réponse | Au revoir |
| `utter_you_are_welcome` | réponse | Réponse à un remerciement |
| `utter_ask_rephrase` | réponse | « Je n'ai pas bien compris. Pouvez-vous reformuler votre question ? » |
| `utter_ask_order_id` | réponse | Demande du numéro de commande (formulaire) |
| `utter_escalated` | réponse | « Je vous mets en relation avec un conseiller. Il verra tout notre échange : vous n'aurez pas à vous répéter. » |
| `utter_sorry` | réponse | Excuse en cas de réclamation |
| `utter_out_of_scope` | réponse | Rappel du périmètre du service client |
| `utter_order_status_cancelled` | réponse | Le client renonce au suivi de commande (`deny` pendant le formulaire) |
| `utter_ask_how_can_help` | réponse | « Je vous écoute, quelle est votre question ? » (le client a une autre question) |
| `utter_default` | réponse | Utilisée par `action_default_fallback` quand le dialogue hésite (`core_fallback_threshold`) |
| `action_session_start` | action | Initialise les slots (pas de message : le backend envoie `/greet` à l'ouverture pour afficher l'accueil) |
| `action_answer_faq` | action | Recherche par thème et mots-clés dans `faq.json` |
| `action_handle_fallback` | action | Compte les `nlu_fallback` consécutifs dans le tracker ; 1re fois → `utter_ask_rephrase`, 2e → escalade (RM1) |
| `action_escalate` | action | Envoie `utter_escalated` et un message *custom* `{type: escalation, reason}`, met `escalated` à vrai, met le bot en pause |
| `validate_order_status_form` | action | Vérifie le format puis l'existence via `GET /api/orders/{id}` |
| `action_order_status` | action | Donne le statut de la commande |

## 5. Partage des responsabilités Rasa / backend

- **Rasa décide du texte de la réponse** (FAQ, reformulation, message d'escalade). C'est ce qui permet de tester tout le dialogue dans `rasa shell` dès le sprint 1.
- **Le backend décide de l'état de la conversation.** Il lit l'intention et la confiance dans le *tracker* de Rasa, publie l'événement correspondant et la machine à états applique RM1. Le seuil est le même des deux côtés (`FALLBACK_THRESHOLD = 0.4`).
- Dans les états `EN_ATTENTE_AGENT` et `EN_COURS_AGENT`, les messages du client **ne sont plus envoyés à Rasa** : ils vont directement à l'agent.

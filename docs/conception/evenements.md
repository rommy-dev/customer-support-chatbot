# Catalogue des événements

**Projet 8 – Chatbot d'assistance client événementiel**

Le projet manipule trois familles d'événements :
1. les **événements Rasa**, qui forment le *tracker* d'une conversation côté NLU ;
2. les **événements applicatifs**, publiés sur le bus du backend (le cœur du projet) ;
3. les **messages WebSocket**, échangés en temps réel avec le navigateur.

**Convention de nommage :** `domaine.action` au passé (`message.received`, `conversation.escalated`). Dans le code : `EventType.MESSAGE_RECEIVED = "message.received"`.

## 1. Événements Rasa (tracker)

Rasa enregistre chaque conversation comme une **suite d'événements** (*event sourcing*) : l'état courant (slots, formulaire actif, dernière intention) est reconstruit en rejouant cette suite.

| Événement Rasa | Signification | Exemple dans le projet |
|---|---|---|
| `SessionStarted` | Début d'une session Rasa | Déclenche `action_session_start` |
| `UserUttered` | Message du client, avec intention, entités et confiance | Lu par le backend pour appliquer RM1 |
| `BotUttered` | Réponse du bot | Réponse FAQ, demande de reformulation |
| `ActionExecuted` | Une action a été exécutée | `action_answer_faq`, `action_escalate` |
| `SlotSet` | Un slot change de valeur | `order_id`, `fallback_count`, `escalated` |
| `ActiveLoop` | Un formulaire démarre ou s'arrête | `order_status_form` |
| `FollowupAction` | Force la prochaine action | Non utilisé : au 2e échec, `action_handle_fallback` escalade elle-même |
| `ConversationPaused` | Le bot cesse de répondre | Émis par `action_escalate` et `action_handle_fallback` lors d'une escalade |
| `ConversationResumed` | Le bot reprend | Non utilisé : après la clôture, une nouvelle conversation ouvre un nouveau tracker |

## 2. Événements applicatifs (bus du backend)

Chaque événement est un objet `Event(type, conversation_id, actor_role, actor_id, data, ts)`. Tous les événements sont **journalisés** dans `conversation_events` (RM5), sauf mention contraire.

| Événement | Émis par | Quand | `data` | Abonnés | Transition |
|---|---|---|---|---|---|
| `session.started` | `conversation_service` | Ouverture d'une conversation (RM4) | `{client_id}` | Journal, WebSocket (admin) | → `NOUVELLE` |
| `message.received` | `message_service` | Message du client reçu | `{message_id, content}` | Journal, machine à états, WebSocket (conversation) | `NOUVELLE → EN_COURS_BOT` |
| `message.sent` | `message_service` | Réponse du bot ou de l'agent enregistrée | `{message_id, sender, content}` | Journal, WebSocket (conversation) | — |
| `nlu.understood` | `message_service` | Intention reconnue avec confiance ≥ 0,4 | `{intent, confidence}` | Journal, machine à états | `CLARIFICATION → EN_COURS_BOT` |
| `nlu.low_confidence` | `message_service` | Intention `nlu_fallback` de Rasa : confiance < 0,4, deux intentions trop proches (`ambiguity_threshold`) ou aucun mot connu ; ou confiance < 0,4 | `{intent, confidence, fallback_count}` | Journal, machine à états | `EN_COURS_BOT → CLARIFICATION`, `CLARIFICATION → EN_ATTENTE_AGENT` |
| `escalation.requested` | `message_service` | Intention `request_human` ou `complain`, message *custom* d'escalade d'une action Rasa, ou bouton « Parler à un conseiller » (`/request_human`, sans passer par Rasa) | `{reason}` | Journal, machine à états | `EN_COURS_BOT` / `CLARIFICATION → EN_ATTENTE_AGENT` |
| `conversation.state_changed` | Abonné machine à états | Après toute transition | `{from, to, trigger}` | Journal, WebSocket (conversation, agents, admin) | — |
| `conversation.escalated` | Abonné machine à états | Entrée dans `EN_ATTENTE_AGENT` | `{escalation_id, reason}` | Journal, affectation (RM2), WebSocket (agents, admin) | — |
| `agent.assigned` | Abonné affectation, ou route « prendre en charge » | Un agent est affecté | `{escalation_id, agent_id, mode: auto\|manuel}` | Journal, machine à états, WebSocket (conversation, agents, admin) | `EN_ATTENTE_AGENT → EN_COURS_AGENT` |
| `agent.availability_changed` | Route agent ou route admin | La disponibilité d'un agent change | `{agent_id, is_available}` | Affectation (RM2 : traite la file d'attente), WebSocket (agents, admin) | — *(non journalisé : pas lié à une conversation)* |
| `conversation.closed` | Route de clôture (agent, admin, ou client tant que le bot répond), ou `message_service` (intention `goodbye`) | Fin de la demande | `{closed_by: bot\|client\|agent\|admin}` | Journal, machine à états, WebSocket (conversation, admin) | `EN_COURS_BOT` / `CLARIFICATION` / `EN_COURS_AGENT → RESOLUE` |
| `feedback.submitted` | Route client | Évaluation de la conversation | `{satisfaction}` | Journal, machine à états, WebSocket (admin) | `RESOLUE → FERMEE` |
| `session.timeout` | `SessionWatcher` | Inactivité > 15 min (RM3) | `{inactive_minutes}` | Journal, machine à états, WebSocket (conversation, admin) | `NOUVELLE` / `EN_COURS_BOT` / `CLARIFICATION → ABANDONNEE`, `RESOLUE → FERMEE` |

**Auteur (`actor_role`)** : `client` pour `message.received` et `feedback.submitted`, `agent` pour une réponse, une prise en charge ou une clôture, `system` pour le bot, la machine à états et les tâches de fond.

Les statistiques de l'admin ne sont pas un abonné : elles sont calculées à la demande à partir de la base (`GET /api/admin/stats`).

**Implémentation des abonnés** (`backend/app/events/handlers.py`, branchés au démarrage de l'application) :
- **Journal** : il est abonné à tout et appelé en premier. Il écrit une ligne dans `conversation_events` par événement lié à une conversation. Un événement refusé par la machine à états n'est pas journalisé (RM5).
- **Machine à états** : elle applique la table des transitions et publie `conversation.state_changed`. Elle remplit aussi `ended_at`, remet `fallback_count` à zéro (RM1) et crée l'`Escalation` en entrant dans `EN_ATTENTE_AGENT`, avant de publier `conversation.escalated`. Une conversation en attente d'un conseiller n'expire pas : son escalade reste dans la file jusqu'à sa prise en charge.
- **Affectation (RM2)** : sur `conversation.escalated` ou quand un agent devient disponible, elle traite la file, de la plus ancienne escalade à la plus récente. L'agent choisi est le moins chargé ; à égalité, celui dont la dernière affectation est la plus ancienne.
- Chaque abonné a sa propre session et **commite avant de publier** l'événement suivant. Les services relisent leurs objets après chaque publication (`publish_event`).

### Exemple de chaîne d'événements : escalade après deux incompréhensions

```mermaid
sequenceDiagram
    participant MS as message_service
    participant Bus as EventBus
    participant SM as Machine à états
    participant AF as Affectation (RM2)
    participant WS as WebSocket

    MS->>Bus: message.received
    MS->>Bus: nlu.low_confidence (1)
    Bus->>SM: EN_COURS_BOT → CLARIFICATION
    SM->>Bus: conversation.state_changed
    MS->>Bus: message.received
    MS->>Bus: nlu.low_confidence (2)
    Bus->>SM: CLARIFICATION → EN_ATTENTE_AGENT
    SM->>Bus: conversation.state_changed
    SM->>Bus: conversation.escalated
    Bus->>AF: choisit l'agent le moins chargé
    AF->>Bus: agent.assigned
    Bus->>SM: EN_ATTENTE_AGENT → EN_COURS_AGENT
    Bus->>WS: notifie le client et l'agent
```

## 3. Messages WebSocket

Connexion : `GET /ws?token=<JWT>`. Le rôle contenu dans le jeton détermine les **salles** rejointes automatiquement :

| Salle | Membres | Reçoit |
|---|---|---|
| `conversation:{id}` | Le client propriétaire, l'agent affecté | Messages, changements d'état, indicateur de saisie |
| `role:agent` | Tous les agents connectés | Nouvelles escalades, affectations, changements d'état, disponibilités |
| `role:admin` | Tous les admins connectés | Ouvertures, changements d'état, escalades, affectations, disponibilités, clôtures, évaluations, expirations (journal et tableau de bord en direct) |

**Enveloppe commune** (dans les deux sens) :

```json
{ "type": "message.sent", "conversation_id": 12, "data": { "...": "..." }, "ts": "2026-11-29T10:12:00Z" }
```

| Sens | Type | Rôle |
|---|---|---|
| Client → serveur | `message.send` | Envoyer un message (devient `message.received` sur le bus). Accepté par le serveur, mais **l'interface ne l'utilise pas** : elle envoie en REST (`POST /api/conversations/{id}/messages`), dont la réponse donne les messages créés ou l'erreur |
| Client → serveur | `typing.start` / `typing.stop` | Indicateur « en train d'écrire » (relayé, non journalisé) |
| Client → serveur | `conversation.join` | Rejoindre la salle d'une conversation (agent) |
| Serveur → client | Événements du bus | `message.sent`, `conversation.state_changed`, `conversation.escalated`, `agent.assigned`, `conversation.closed`, `session.timeout` |
| Serveur → client | `error` | Requête refusée (rôle non autorisé, transition invalide) |
| Client → serveur | `conversation.leave` | Quitter la salle d'une conversation |
| Client ↔ serveur | `ping` / `pong` | Maintien de la connexion |
| Serveur → client | `connection.ready` | Première enveloppe après connexion : `{user, rooms}` |
| Serveur → client | `conversation.joined` / `conversation.left` | Confirmation d'une entrée ou d'une sortie de salle |

**Implémentation** (`backend/app/ws/`, abonné `WebSocketHandler` dans `app/events/handlers.py`) :
- **Connexion :** un jeton absent, invalide ou expiré est refusé dès la poignée de main (HTTP 403, code 4401 côté application).
  - Un client rejoint la salle de sa conversation active.
  - Un agent rejoint `role:agent` et les salles de ses conversations actives.
  - Un admin rejoint `role:admin`.
- **Salles rejointes en cours de route :** le client entre dans une salle quand il ouvre une conversation (`session.started`), l'agent quand il est affecté (`agent.assigned`). L'expéditeur d'un `message.send` entre aussi dans la salle.
- **Contenu des événements :** ils sont complétés comme dans l'API REST, avec `data.message` pour `message.*`, `data.escalation` pour `conversation.escalated` et `data.conversation` pour les changements d'état, l'affectation et la clôture. Chaque enveloppe porte `actor: {role, id}`.
- **Ordre :** la diffusion passe juste après le journal et avant la machine à états. Le navigateur reçoit donc la cause avant ses conséquences : `message.received` puis `conversation.state_changed`, ou `conversation.escalated` → `agent.assigned` → `conversation.state_changed`.
- **Erreurs :** une enveloppe `error` porte `data: {detail, request}`, plus `state` et `event` en cas de transition refusée.

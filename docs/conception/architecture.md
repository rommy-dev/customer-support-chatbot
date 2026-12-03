# Architecture

**Projet 8 – Chatbot d'assistance client événementiel**

Trois applications indépendantes qui ne communiquent qu'en **HTTP** et en **WebSocket**. Le backend est le seul point d'entrée du navigateur : le frontend ne parle jamais directement à Rasa.

## 1. Vue d'ensemble

```mermaid
flowchart LR
    subgraph navigateur["Navigateur"]
        spa["Frontend React + TS<br/>Vite · :5173<br/>espaces client / agent / admin"]
    end

    subgraph backend["Backend FastAPI · Python 3.12 · :8000"]
        direction TB
        api["Routes REST /api<br/>(JWT + require_role)"]
        ws["Endpoint /ws?token=…<br/>ConnectionManager"]
        services["Services<br/>message · conversation · escalation"]
        bus(("EventBus<br/>publish / subscribe"))
        handlers["Abonnés<br/>journal · machine à états<br/>affectation · WebSocket"]
        watcher["SessionWatcher<br/>tâche de fond 60 s"]
        rasaclient["RasaClient (HTTPX)"]

        api --> services
        ws --> services
        services --> bus
        watcher --> bus
        bus --> handlers
        handlers --> ws
        services --> rasaclient
    end

    db[("SQLite<br/>chatbot.sqlite")]
    kb[/"knowledge_base/<br/>faq.json"/]

    subgraph rasa["Rasa · Python 3.10"]
        direction TB
        rasaserver["Rasa server · :5005<br/>NLU (DIET) + dialogues"]
        actions["Action server · :5055<br/>Rasa SDK"]
        rasaserver -- "webhook actions" --> actions
    end

    spa -- "HTTP REST + JWT" --> api
    spa <-- "WebSocket (événements)" --> ws
    services --> db
    handlers --> db
    rasaclient -- "POST /webhooks/rest/webhook<br/>GET /conversations/{id}/tracker" --> rasaserver
    actions -- "lecture" --> kb
    actions -- "GET /api/orders/{id}" --> api
```

| Composant | Technologie | Port | Rôle |
|---|---|---|---|
| Frontend | React, TypeScript, Vite, Tailwind, shadcn/ui | 5173 | Interface des trois rôles, temps réel via WebSocket |
| Backend | FastAPI, SQLAlchemy, Pydantic, HTTPX | 8000 | Authentification, API, **bus d'événements**, **machine à états**, journal |
| Rasa server | Rasa Open Source 3.6 | 5005 | Compréhension (intention, entités, confiance) et choix de la réponse |
| Action server | Rasa SDK 3.6 | 5055 | Actions personnalisées : FAQ JSON, suivi de commande, escalade |
| Base de données | SQLite | — | Utilisateurs, commandes, conversations, messages, escalades, journal |
| Base de connaissances | Fichier JSON | — | Questions et réponses de la FAQ (exigence du cahier). Lue par le serveur d'actions, modifiée à la main (pas d'éditeur dans l'application) |

## 2. Parcours d'un message client

```mermaid
sequenceDiagram
    autonumber
    participant C as Client (navigateur)
    participant B as Backend
    participant Bus as EventBus
    participant R as Rasa
    participant A as Action server

    C->>B: POST /api/conversations/{id}/messages (REST + JWT)
    B->>Bus: publish message.received
    Bus-->>B: journal + machine à états
    B->>R: POST /webhooks/rest/webhook
    R->>A: action_answer_faq
    A-->>R: réponse tirée de faq.json
    R-->>B: réponses du bot
    B->>R: GET /conversations/{id}/tracker
    R-->>B: intention + confiance
    alt confiance ≥ 0,4
        B->>Bus: publish nlu.understood
    else confiance < 0,4, ou nlu_fallback
        B->>Bus: publish nlu.low_confidence
    end
    B->>Bus: publish message.sent
    Bus-->>C: message.sent (WebSocket, autres onglets et agent)
    B-->>C: 201 + messages créés (réponse HTTP)
```

Le navigateur **envoie** en REST et **reçoit** en WebSocket. La réponse HTTP porte les messages créés ou l'erreur (affichée en *toast*) ; le WebSocket pousse les mêmes messages et les changements d'état à tous les membres de la salle. Les doublons sont écartés par l'identifiant du message.

**Détails du pipeline** (`backend/app/services/message_service.py`) :
- Une conversation du backend correspond à un *tracker* Rasa : `sender = "conversation-{id}"`.
- Quand le FallbackClassifier répond `nlu_fallback`, la confiance enregistrée est celle de la meilleure vraie intention (celle qui était trop faible), et non le seuil. Un message sans aucun mot connu (composant `UnknownWordsFallback`) est enregistré avec une confiance nulle.
- Les intentions `request_human` et `complain`, ou le message *custom* `{type: escalation}` d'une action Rasa, publient `escalation.requested`. Le motif `complaint` de Rasa devient `complain` côté backend.
- Les réponses rapides (boutons) du bot sont enregistrées dans `messages.buttons`.
- Si Rasa ne répond pas, un message `system` invite à réessayer ou à demander un conseiller ; la conversation reste utilisable.
- Si le backend escalade alors que Rasa ne l'a pas fait (tracker Rasa en mémoire, reparti de zéro après un redémarrage), la réponse de Rasa est remplacée par le message d'escalade : le texte suit toujours l'état de la conversation.
- À l'ouverture d'une conversation, le backend envoie `/greet` pour afficher l'accueil et les thèmes.

## 3. Choix d'architecture

- **Deux projets Python séparés.** Rasa 3.6 exige Python ≤ 3.10 et fige d'anciennes dépendances, incompatibles avec FastAPI et Pydantic v2.
- **Le backend comme orchestrateur.** Il appelle Rasa, puis lit l'intention et la confiance dans le *tracker* de la conversation. Il peut ainsi appliquer RM1 et journaliser chaque message, sans que Rasa ait accès à la base.
- **Bus d'événements interne.** Les services publient des événements et ne connaissent pas leurs consommateurs. Le journal, la machine à états, l'affectation et la diffusion WebSocket sont des abonnés indépendants (pattern Observer).
- **WebSocket pour le temps réel.** Le serveur pousse les événements vers des *salles* (une par conversation, une par rôle). Aucun rechargement de page n'est nécessaire.
- **Authentification par JWT.** Le jeton porte l'identifiant et le rôle. Il est vérifié sur chaque route REST et à la connexion WebSocket.
- **Suivi de commande par le bot.** Le backend joint à chaque message du client un jeton de 2 minutes, de portée `orders:read`, dans les métadonnées envoyées à Rasa. Les actions appellent `GET /api/orders/{id}` avec lui : elles ne voient que les commandes de ce client, et ce jeton est refusé par toutes les autres routes.

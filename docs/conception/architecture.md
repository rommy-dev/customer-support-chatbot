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
    services -- "lecture / écriture (admin)" --> kb
```

| Composant | Technologie | Port | Rôle |
|---|---|---|---|
| Frontend | React, TypeScript, Vite, Tailwind, shadcn/ui | 5173 | Interface des trois rôles, temps réel via WebSocket |
| Backend | FastAPI, SQLAlchemy, Pydantic, HTTPX | 8000 | Authentification, API, **bus d'événements**, **machine à états**, journal |
| Rasa server | Rasa Open Source 3.6 | 5005 | Compréhension (intention, entités, confiance) et choix de la réponse |
| Action server | Rasa SDK 3.6 | 5055 | Actions personnalisées : FAQ JSON, suivi de commande, escalade |
| Base de données | SQLite | — | Utilisateurs, commandes, conversations, messages, escalades, journal |
| Base de connaissances | Fichier JSON | — | Questions et réponses de la FAQ (exigence du cahier) |

## 2. Parcours d'un message client

```mermaid
sequenceDiagram
    autonumber
    participant C as Client (navigateur)
    participant B as Backend
    participant Bus as EventBus
    participant R as Rasa
    participant A as Action server

    C->>B: message.send (WebSocket)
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
    else confiance < 0,4
        B->>Bus: publish nlu.low_confidence
    end
    B->>Bus: publish message.sent
    Bus-->>C: message.sent (WebSocket)
```

## 3. Choix d'architecture

- **Deux projets Python séparés.** Rasa 3.6 exige Python ≤ 3.10 et fige d'anciennes dépendances, incompatibles avec FastAPI et Pydantic v2.
- **Le backend comme orchestrateur.** Il appelle Rasa, puis lit l'intention et la confiance dans le *tracker* de la conversation. Il peut ainsi appliquer RM1 et journaliser chaque message, sans que Rasa ait accès à la base.
- **Bus d'événements interne.** Les services publient des événements et ne connaissent pas leurs consommateurs. Le journal, la machine à états, l'affectation et la diffusion WebSocket sont des abonnés indépendants (pattern Observer).
- **WebSocket pour le temps réel.** Le serveur pousse les événements vers des *salles* (une par conversation, une par rôle). Aucun rechargement de page n'est nécessaire.
- **Authentification par JWT.** Le jeton porte l'identifiant et le rôle. Il est vérifié sur chaque route REST et à la connexion WebSocket.

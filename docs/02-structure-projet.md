# Structure du projet

**Projet 8 – Chatbot d'assistance client événementiel**

Monorepo avec trois applications indépendantes qui communiquent uniquement en HTTP et en WebSocket :

| Application | Langage | Port | Gestion des dépendances |
|---|---|---|---|
| `rasa/` (Rasa server + action server) | Python **3.10** | 5005 / 5055 | uv (projet séparé) |
| `backend/` (FastAPI) | Python **3.12** | 8000 | uv (projet séparé) |
| `frontend/` (React + Vite) | TypeScript | 5173 | npm |

> **Pourquoi deux projets Python ?** Rasa 3.x ne supporte que Python ≤ 3.10 et fige d'anciennes versions de ses dépendances, ce qui entre en conflit avec FastAPI et Pydantic v2. Les séparer évite tout conflit de dépendances.

---

## Arborescence

```
customer-support-chatbot/
├── README.md                     # Installation, lancement, comptes de démo
├── Makefile                      # make dev | train | seed | test | reset-demo | package
├── docker-compose.yml            # rasa, rasa-actions, backend, frontend
├── .env.example                  # Variables d'environnement documentées
├── .gitignore
│
├── knowledge_base/               # ★ Base de connaissances JSON (exigence du cahier)
│   ├── faq.json                  #   Entrées FAQ : topic, questions, answer, keywords
│   └── faq.schema.json           #   Schéma JSON de validation
│
├── rasa/                         # ── NLU et dialogues (Python 3.10) ──
│   ├── pyproject.toml
│   ├── uv.lock
│   ├── requirements.txt          # Généré par `uv export` (pour le livrable)
│   ├── config.yml                # Pipeline NLU + policies (FallbackClassifier)
│   ├── domain.yml                # Intents, entities, slots, responses, forms, actions
│   ├── endpoints.yml             # action_endpoint (+ tracker_store optionnel)
│   ├── credentials.yml           # Canal REST
│   ├── data/
│   │   ├── nlu.yml               # Exemples d'entraînement par intention
│   │   ├── lookups/faq_topics.yml # Lookup + synonymes de faq_topic (Rasa 3 : format YAML)
│   │   ├── rules.yml
│   │   └── stories.yml
│   ├── actions/
│   │   ├── __init__.py
│   │   ├── actions.py            # Point d'entrée : importe toutes les actions
│   │   ├── faq.py                # action_answer_faq (lecture et recherche dans faq.json)
│   │   ├── orders.py             # validate_order_status_form, action_order_status
│   │   ├── escalation.py         # action_handle_fallback, action_escalate
│   │   ├── session.py            # action_session_start
│   │   └── backend_client.py     # Client HTTPX vers l'API FastAPI
│   ├── tests/
│   │   ├── test_stories.yml      # rasa test core
│   │   └── test_actions.py       # Pytest sur les actions
│   ├── models/                   # Modèles entraînés (ignoré par Git)
│   ├── Dockerfile                # Image rasa/rasa:3.6.x
│   └── Dockerfile.actions        # Image rasa/rasa-sdk:3.6.x
│
├── backend/                      # ── API et logique métier (Python 3.12) ──
│   ├── pyproject.toml
│   ├── uv.lock
│   ├── requirements.txt          # Généré par `uv export`
│   ├── alembic.ini
│   ├── alembic/
│   │   ├── env.py
│   │   └── versions/             # Migrations
│   ├── app/
│   │   ├── main.py               # Création de l'app, CORS, routers, lifespan (bus, tâches de fond)
│   │   ├── core/
│   │   │   ├── config.py         # Settings (pydantic-settings)
│   │   │   ├── database.py       # Engine, SessionLocal, Base
│   │   │   └── security.py       # ★ Hash argon2 (pwdlib), création/validation JWT (PyJWT)
│   │   ├── models/               # SQLAlchemy
│   │   │   ├── user.py
│   │   │   ├── order.py
│   │   │   ├── conversation.py
│   │   │   ├── message.py
│   │   │   ├── escalation.py
│   │   │   └── conversation_event.py   # ★ Journal des conversations
│   │   ├── schemas/              # Pydantic (Create / Read / Update)
│   │   ├── events/               # ★ Cœur événementiel
│   │   │   ├── types.py          # Enum EventType + dataclass Event
│   │   │   ├── bus.py            # EventBus async (subscribe / publish), pattern Observer
│   │   │   └── handlers.py       # Abonnés : journal, machine à états, WebSocket, affectation
│   │   ├── domain/
│   │   │   └── state_machine.py  # ★ États, table de transitions, InvalidTransition
│   │   ├── services/
│   │   │   ├── conversation_service.py
│   │   │   ├── message_service.py      # Pipeline d'un message client
│   │   │   ├── escalation_service.py   # Création et affectation (RM2)
│   │   │   ├── rasa_client.py          # HTTPX async vers Rasa
│   │   │   ├── faq_service.py          # Lecture/écriture de knowledge_base/faq.json
│   │   │   ├── stats_service.py
│   │   │   └── session_watcher.py      # Tâche de fond : timeout d'inactivité (RM3)
│   │   ├── api/
│   │   │   ├── deps.py           # get_db, get_current_user, require_role(...)
│   │   │   └── routes/
│   │   │       ├── auth.py
│   │   │       ├── conversations.py
│   │   │       ├── messages.py
│   │   │       ├── escalations.py
│   │   │       ├── orders.py
│   │   │       ├── faq.py
│   │   │       └── admin.py
│   │   └── ws/
│   │       ├── manager.py        # ConnectionManager (salles par conversation et par rôle)
│   │       └── routes.py         # Endpoint /ws
│   ├── scripts/
│   │   ├── seed.py               # ★ ≥ 10 enregistrements par table
│   │   └── export_schema.py      # Génère db/schema.sql
│   ├── db/
│   │   ├── schema.sql            # Script SQL de la base initiale (livrable)
│   │   └── chatbot.sqlite        # Base initiale peuplée (livrable)
│   ├── tests/
│   │   ├── conftest.py           # Base en mémoire, client de test, Rasa simulé, fixtures par rôle
│   │   ├── test_auth.py          # Inscription, connexion, JWT, 403 par rôle
│   │   ├── test_state_machine.py
│   │   ├── test_event_bus.py
│   │   ├── test_conversations_api.py
│   │   ├── test_message_pipeline.py
│   │   ├── test_escalations.py
│   │   └── test_websocket.py
│   └── Dockerfile
│
├── frontend/                     # ── Interface web (React + TS) ──
│   ├── package.json
│   ├── vite.config.ts
│   ├── tsconfig.json
│   ├── components.json           # Config shadcn/ui
│   ├── index.html
│   ├── src/
│   │   ├── main.tsx
│   │   ├── App.tsx
│   │   ├── router.tsx            # Routes + redirection selon le rôle connecté
│   │   ├── lib/
│   │   │   ├── api.ts            # Instance Axios + intercepteur (Bearer, 401 → logout)
│   │   │   ├── ws.ts             # Client WebSocket (reconnexion)
│   │   │   ├── query-client.ts
│   │   │   └── utils.ts
│   │   ├── types/                # Types partagés (Conversation, Message, Event…)
│   │   ├── schemas/              # Schémas Zod
│   │   ├── stores/
│   │   │   ├── auth-store.ts     # Zustand
│   │   │   └── chat-store.ts
│   │   ├── hooks/
│   │   │   ├── use-websocket.ts
│   │   │   ├── use-conversations.ts   # TanStack Query
│   │   │   └── use-escalations.ts
│   │   ├── components/
│   │   │   ├── ui/               # Composants shadcn générés
│   │   │   ├── chat/             # ChatWindow, MessageBubble, TypingIndicator, QuickReplies
│   │   │   ├── auth/             # ProtectedRoute (garde par rôle)
│   │   │   └── layout/           # ClientLayout, AgentLayout, AdminLayout, Navbar, StateBadge
│   │   ├── features/
│   │   │   ├── auth/LoginPage.tsx
│   │   │   ├── auth/RegisterPage.tsx
│   │   │   ├── client/ClientChatPage.tsx
│   │   │   ├── agent/AgentQueuePage.tsx
│   │   │   ├── agent/AgentConversationPage.tsx
│   │   │   ├── admin/DashboardPage.tsx
│   │   │   ├── admin/ConversationLogPage.tsx   # ★ Journal des conversations
│   │   │   └── admin/FaqEditorPage.tsx         # Optionnel
│   │   └── test/setup.ts
│   ├── nginx.conf
│   └── Dockerfile
│
├── docs/
│   ├── 01-etapes-detaillees.md
│   ├── 02-structure-projet.md
│   ├── 03-sprints.md
│   ├── conception/
│   │   ├── domaine-metier.md      # Contexte fictif, acteurs, règles RM1–RM5
│   │   ├── cas-utilisation.md     # Diagrammes Mermaid
│   │   ├── classes.md
│   │   ├── sequences.md
│   │   ├── etats-conversation.md
│   │   ├── intentions.md          # Catalogue des intentions, entités, slots
│   │   ├── evenements.md          # Catalogue des événements (Rasa, bus, WebSocket)
│   │   ├── architecture.md
│   │   └── img/                   # Exports PNG pour le livre
│   └── livre/
│       ├── livre.docx             # Source du livre (IMRED, Word)
│       └── livre.pdf              # Export final
│
├── captures/                     # ★ Captures d'écran (livrable)
│
└── livraison/
    └── build-archive.sh          # Prépare les dossiers -code / -livre avant compression WinRAR
```

Les éléments marqués ★ répondent directement à une exigence explicite du cahier des charges.

---

## Modèle de données

```mermaid
erDiagram
    USERS ||--o{ CONVERSATIONS : "client"
    USERS ||--o{ CONVERSATIONS : "agent"
    USERS ||--o{ ORDERS : passe
    CONVERSATIONS ||--o{ MESSAGES : contient
    CONVERSATIONS ||--o{ ESCALATIONS : genere
    CONVERSATIONS ||--o{ CONVERSATION_EVENTS : journalise
    USERS ||--o{ ESCALATIONS : "traite"

    USERS { int id PK; string name; string email UK; string password_hash; string role; bool is_available; bool is_active; datetime created_at }
    ORDERS { string id PK; int client_id FK; string status; float amount; datetime ordered_at; datetime delivered_at }
    CONVERSATIONS { int id PK; int client_id FK; int agent_id FK; string state; int fallback_count; int satisfaction; datetime started_at; datetime last_activity_at; datetime ended_at }
    MESSAGES { int id PK; int conversation_id FK; string sender; text content; string intent; float confidence; datetime created_at }
    ESCALATIONS { int id PK; int conversation_id FK; int agent_id FK; string reason; string status; datetime created_at; datetime assigned_at; datetime resolved_at }
    CONVERSATION_EVENTS { int id PK; int conversation_id FK; string type; string actor_role; int actor_id FK; json payload; datetime created_at }
```

---

## Variables d'environnement

La liste de référence, avec les valeurs par défaut, est **`.env.example`** à la racine du dépôt : on le copie en `.env` avant le premier lancement. Ce document ne la recopie pas, pour qu'il n'y ait qu'une seule source à tenir à jour.

À savoir :
- **Chemins relatifs à la racine du dépôt.** `DATABASE_URL=sqlite:///backend/db/chatbot.sqlite` et `FAQ_PATH=knowledge_base/faq.json` sont résolus depuis la racine, quel que soit le dossier de lancement (backend et actions Rasa). Un chemin absolu est aussi accepté.
- **Qui lit le fichier `.env` :** le backend (pydantic-settings) et le frontend (Vite, `envDir` réglé sur la racine, variables `VITE_*`). Le serveur Rasa et le serveur d'actions **ne lisent pas** `.env` : les actions prennent `BACKEND_URL` et `FAQ_PATH` dans l'environnement du processus, sinon leurs valeurs par défaut (`http://localhost:8000`, `knowledge_base/faq.json`), qui suffisent en local.
- **Seuil commun :** `FALLBACK_THRESHOLD` (backend) doit rester égal au `threshold` du `FallbackClassifier` de `rasa/config.yml` (0,4).

---

## Commandes de lancement (sans Docker)

```bash
# Terminal 1 – Rasa
cd rasa && uv sync && uv run rasa train && uv run rasa run --enable-api --cors "*"
# Terminal 2 – Action server
cd rasa && uv run rasa run actions
# Terminal 3 – Backend
cd backend && uv sync && uv run alembic upgrade head && uv run python -m scripts.seed && uv run uvicorn app.main:app --reload
# Terminal 4 – Frontend
cd frontend && npm install && npm run dev
```

Avec Docker : `docker compose up --build`.

## Conventions

- **Branches** : `main` (stable), `develop` (intégration), `feat/*`, `fix/*`, `docs/*`.
- **Commits** : Conventional Commits.
- **Python** : `ruff` pour le lint et le formatage, typage partout.
- **TypeScript** : `strict: true`, ESLint + Prettier.
- **Nommage des événements** : `domaine.action` au passé (`message.received`, `conversation.escalated`).

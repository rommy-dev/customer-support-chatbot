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
├── README.md                     # Installation (avec et sans Docker), comptes de démo, tests, dépannage
├── docker-compose.yml            # rasa, actions, backend, frontend (docker compose up --build)
├── .env.example                  # ★ Liste de référence des variables d'environnement
├── .gitignore
├── PRODUCT.md                    # Produit : utilisateurs, périmètre, principes
├── DESIGN.md                     # Système de design de l'interface
│
├── knowledge_base/               # ★ Base de connaissances JSON (exigence du cahier)
│   ├── faq.json                  #   Entrées FAQ : topic, questions, answer, keywords
│   └── faq.schema.json           #   Schéma JSON de validation
│
├── rasa/                         # ── NLU et dialogues (Python 3.10) ──
│   ├── pyproject.toml
│   ├── uv.lock
│   ├── requirements.txt          # Généré par uv export (installation pip possible)
│   ├── config.yml                # Pipeline NLU (DIET, FallbackClassifier, UnknownWordsFallback) + policies
│   ├── domain.yml                # Intents, entities, slots, responses, forms, actions
│   ├── endpoints.yml             # action_endpoint (tracker store SQL en commentaire)
│   ├── endpoints.docker.yml      # Idem dans Docker Compose (hôte actions:5055)
│   ├── credentials.yml           # Canal REST
│   ├── data/
│   │   ├── nlu.yml               # Exemples d'entraînement par intention
│   │   ├── lookups/faq_topics.yml # Lookup + synonymes de faq_topic
│   │   ├── rules.yml
│   │   └── stories.yml
│   ├── actions/
│   │   ├── __init__.py
│   │   ├── actions.py            # Point d'entrée : importe toutes les actions
│   │   ├── faq.py                # action_answer_faq (lecture et recherche dans faq.json)
│   │   ├── orders.py             # validate_order_status_form, action_order_status (appel de l'API via requests)
│   │   ├── escalation.py         # action_handle_fallback, action_escalate
│   │   └── session.py            # action_session_start
│   ├── components/
│   │   └── unknown_words.py      # UnknownWordsFallback : message sans mot connu → nlu_fallback
│   ├── tests/
│   │   ├── test_stories.yml      # rasa test core
│   │   ├── test_actions.py       # Pytest : FAQ, fallback, escalade, session
│   │   ├── test_orders.py        # Pytest : suivi de commande
│   │   └── test_unknown_words.py # Pytest : détection du charabia
│   ├── models/                   # Modèles entraînés (ignoré par Git)
│   ├── Dockerfile                # Serveur Rasa (modèle entraîné pendant le build)
│   └── Dockerfile.actions        # Serveur d'actions (rasa-sdk)
│
├── backend/                      # ── API et logique métier (Python 3.12) ──
│   ├── pyproject.toml
│   ├── uv.lock
│   ├── requirements.txt          # Généré par uv export (installation pip possible)
│   ├── alembic.ini
│   ├── alembic/
│   │   ├── env.py
│   │   └── versions/             # 3 migrations : users ; orders, conversations, messages, escalations, events ; boutons
│   ├── app/
│   │   ├── main.py               # Création de l'app, CORS, routers, gestion des erreurs, lifespan (abonnés, session_watcher)
│   │   ├── core/
│   │   │   ├── config.py         # Settings (pydantic-settings, lit le .env de la racine)
│   │   │   ├── database.py       # Engine, SessionLocal, Base, dates GMT+3 (TZDateTime)
│   │   │   ├── log_redaction.py  # Masque le jeton dans les journaux
│   │   │   └── security.py       # ★ Hash argon2 (pwdlib), JWT (PyJWT), jeton « commandes » de Rasa
│   │   ├── models/               # SQLAlchemy
│   │   │   ├── user.py
│   │   │   ├── order.py
│   │   │   ├── conversation.py
│   │   │   ├── message.py
│   │   │   ├── escalation.py
│   │   │   └── conversation_event.py   # ★ Journal des conversations
│   │   ├── schemas/              # Pydantic : auth, user, conversation, escalation, order, admin
│   │   ├── events/               # ★ Cœur événementiel
│   │   │   ├── types.py          # Enum EventType + dataclass Event
│   │   │   ├── bus.py            # EventBus async (subscribe / publish), pattern Observer
│   │   │   └── handlers.py       # Abonnés : journal, WebSocket, machine à états, affectation
│   │   ├── domain/
│   │   │   └── state_machine.py  # ★ États, table de transitions, InvalidTransition
│   │   ├── services/
│   │   │   ├── conversation_service.py # Ouverture/reprise (RM4), clôture, évaluation
│   │   │   ├── message_service.py      # Pipeline d'un message client
│   │   │   ├── escalation_service.py   # File, prise en charge, affectation (RM2), disponibilité
│   │   │   ├── order_service.py        # Commandes visibles selon le rôle
│   │   │   ├── user_service.py         # Création de comptes, désactivation
│   │   │   ├── stats_service.py        # Tableau de bord admin
│   │   │   ├── rasa_client.py          # HTTPX async vers Rasa
│   │   │   ├── publishing.py           # publish_event : publie puis relit la session
│   │   │   ├── errors.py               # Erreurs métier → HTTP
│   │   │   └── session_watcher.py      # Tâche de fond : timeout d'inactivité (RM3)
│   │   ├── api/
│   │   │   ├── deps.py           # get_db, get_current_user, require_role(...)
│   │   │   └── routes/
│   │   │       ├── auth.py           # register, login, me
│   │   │       ├── conversations.py  # ouverture, historique, messages, clôture, évaluation
│   │   │       ├── escalations.py    # file, prise en charge
│   │   │       ├── agents.py         # disponibilité, liste des agents
│   │   │       ├── orders.py         # « Mes commandes », suivi par Rasa
│   │   │       └── admin.py          # comptes, journal, statistiques
│   │   └── ws/
│   │       ├── manager.py        # ConnectionManager (salles par conversation et par rôle)
│   │       └── routes.py         # Endpoint /ws
│   ├── scripts/
│   │   ├── seed.py               # ★ ≥ 10 enregistrements par table (vide la base puis la remplit)
│   │   ├── demo_conversations.py # Les 17 conversations de démo
│   │   ├── timeline.py           # Dates des données de démo
│   │   ├── replay.py             # Rejoue une conversation (messages + journal) sans Rasa
│   │   └── export_schema.py      # Génère db/schema.sql
│   ├── db/
│   │   ├── schema.sql            # Script SQL de la base initiale (livrable)
│   │   └── chatbot.sqlite        # Base de démo, générée par le seed (ignorée par Git, jointe à l'archive)
│   ├── tests/                    # Pytest : un fichier par domaine (voir docs/tests/test-backend.md)
│   └── Dockerfile                # Migrations + seed --if-empty, puis uvicorn
│
├── frontend/                     # ── Interface web (React + TS) ──
│   ├── README.md                 # Commandes, configuration, organisation de src/
│   ├── package.json
│   ├── vite.config.ts            # envDir = racine du dépôt (.env partagé)
│   ├── vitest.config.ts
│   ├── tsconfig.json
│   ├── components.json           # Config shadcn/ui
│   ├── index.html
│   ├── public/                   # Favicon, icônes, manifest.json
│   │   └── images/               # Photos des 12 produits et du hero
│   ├── src/
│   │   ├── main.tsx
│   │   ├── App.tsx
│   │   ├── router.tsx            # Routes par rôle (ProtectedRoute / GuestRoute)
│   │   ├── lib/                  # api.ts (Axios + intercepteur), ws.ts (reconnexion), *-api.ts, roles.ts
│   │   ├── types/                # Types partagés (Conversation, Message, Order, User, admin)
│   │   ├── schemas/auth.ts       # Schémas Zod des formulaires
│   │   ├── stores/auth-store.ts  # Zustand (session persistée)
│   │   ├── hooks/                # use-websocket, use-auth-session, use-in-view, use-mobile…
│   │   ├── data/                 # Catalogue (products.json), thèmes de l'assistant
│   │   ├── components/
│   │   │   ├── ui/               # Composants shadcn générés
│   │   │   ├── chat/             # ChatWindow, MessageBubble, QuickReplies, Composer, StatusBanner, ConversationEnd
│   │   │   ├── auth/             # ProtectedRoute, GuestRoute, AuthCard
│   │   │   ├── brand/            # Wordmark (logo)
│   │   │   └── layout/           # RoleLayouts, PublicNavbar, PublicFooter, UserMenu
│   │   ├── features/
│   │   │   ├── public/           # Landing : Hero, CatalogSection, AssistantSection, ClosingSection
│   │   │   ├── auth/             # LoginPage, RegisterPage
│   │   │   ├── client/           # ClientChatPage, PastConversationPage, OrderList, ConversationHistory
│   │   │   ├── agent/            # AgentQueuePage, AgentConversationPage
│   │   │   ├── admin/            # DashboardPage, JournalPage, JournalDetailPage (★ journal), UsersPage
│   │   │   ├── profile/          # ProfilePage (lecture seule, les trois rôles)
│   │   │   └── NotFoundPage.tsx
│   │   └── test/setup.ts
│   ├── docker/nginx.conf         # nginx : fichiers du build, routes de la SPA, proxy /api et /ws
│   ├── docker/proxy-headers.inc  # En-têtes transmis au backend par le proxy
│   └── Dockerfile                # Build Vite, puis nginx
│
├── docs/
│   ├── 01-etapes-detaillees.md
│   ├── 02-structure-projet.md
│   ├── 03-sprints.md
│   ├── conception/
│   │   ├── domaine-metier.md      # Contexte fictif, acteurs, règles RM1–RM5
│   │   ├── cas-utilisation.md
│   │   ├── classes.md
│   │   ├── etats-conversation.md  # Machine à états (diagramme et table)
│   │   ├── intentions.md          # Catalogue des intentions, entités, slots
│   │   ├── evenements.md          # Catalogue des événements (Rasa, bus, WebSocket)
│   │   └── architecture.md        # Composants et parcours d'un message (séquence)
│   ├── tests/
│   │   ├── test-backend.md        # Résultats Pytest et couverture
│   │   ├── test-rasa.md           # Évaluation NLU et dialogues
│   │   ├── test-integration-sprint2.md
│   │   └── rasa/                  # Matrices de confusion, rapport des intentions
│   └── livre/
│       └── livre.docx             # Source du livre (IMRED, Word) ; export PDF à la tâche 3.10
│
└── captures/                     # ★ Captures d'écran (livrable), numérotées par espace
    ├── 01 à 05  vitrine et authentification
    ├── 06 à 14  espace client
    ├── 15 à 17  espace conseiller
    ├── 18 à 22  espace administrateur
    └── 23 à 25  profil, déconnexion, mobile
```

Les éléments marqués ★ répondent directement à une exigence explicite du cahier des charges. Les éléments « à venir » sont prévus aux tâches 3.9 à 3.11 de `03-sprints.md`.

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
    ORDERS { string id PK; int client_id FK; string status; decimal amount; datetime ordered_at; datetime delivered_at }
    CONVERSATIONS { int id PK; int client_id FK; int agent_id FK; string state; int fallback_count; int satisfaction; datetime started_at; datetime last_activity_at; datetime ended_at }
    MESSAGES { int id PK; int conversation_id FK; string sender; text content; string intent; float confidence; json buttons; datetime created_at }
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

## Lancement avec Docker

```bash
docker compose up --build
```

Interface sur `http://localhost:5173`, ou `http://<IP>:5173` depuis un autre appareil du réseau local ; API sur `http://localhost:8000/docs`. nginx (service `frontend`) transmet `/api` et `/ws` au backend : le build utilise des chemins relatifs, donc aucune adresse IP n'y est figée, et seul le port 5173 est ouvert au réseau (8000, 5005 et 5055 sont publiés sur `127.0.0.1`). Le premier build entraîne le modèle Rasa (quelques minutes). Au premier démarrage, le backend applique les migrations et remplit la base (`seed --if-empty`) dans le volume `backend-db` ; les démarrages suivants gardent les données. `knowledge_base/` est monté en lecture seule dans `actions` (réponses FAQ) et `backend` (conversations de démo du seed) : modifier `faq.json` ne demande qu'un `docker compose restart actions`. `docker compose down -v` supprime le volume et repart d'une base de démo neuve.

## Conventions

- **Branches** : `main` (stable), `develop` (intégration), `feat/*`, `fix/*`, `test/*`, `docs/*`, `chore/*`, `hotfix/*` (détail dans `03-sprints.md`).
- **Commits** : Conventional Commits.
- **Python** : `ruff` pour le lint et le formatage, typage partout.
- **TypeScript** : mode strict (par défaut depuis TypeScript 6), `noUnused*`, ESLint ; pas de Prettier configuré.
- **Nommage des événements** : `domaine.action` au passé (`message.received`, `conversation.escalated`).

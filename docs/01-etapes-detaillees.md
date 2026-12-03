# Étapes détaillées de réalisation

**Projet 8 – Chatbot d'assistance client événementiel**
Cours : Programmation Événementielle – M1-EN 2026
Dépôt : **vendredi 04 décembre 2026, 12h00–16h00, Bureau Anktaso** (présence des deux membres obligatoire)
Gel du code : **mercredi 02 décembre 2026 au soir**

> Voir aussi : [02-structure-projet.md](02-structure-projet.md) et [03-sprints.md](03-sprints.md).
>
> Ce document suit ce qui est réellement implémenté (mis à jour le 29/11, après les captures). Les éléments encore à faire sont marqués **à venir**, avec leur tâche de `03-sprints.md`. Le détail de référence est dans `docs/conception/`.

---

## Rappel des exigences du cahier (à cocher en fin de projet)

| Exigence | Où elle est traitée |
|---|---|
| Python (Rasa ou NLP simple) | Étapes 3 à 6 |
| Interface web | Étapes 9 et 10 |
| **Base de connaissances JSON** | Étape 3.6 et étape 6 (`knowledge_base/faq.json`) |
| Git | Étape 1 |
| Événements de conversation (message reçu / envoyé) | Étape 5 (bus d'événements) et étape 10 |
| Machine à états conversationnelle | Étape 5 |
| Gestion de sessions | Étape 8 |
| Escalade vers un agent humain | Étapes 6 et 8 |
| Journal des conversations | Étapes 5, 8 et 9 (vue admin) |
| Code source + config + BDD initiale + ≥10 enregistrements/table + README + `captures/` | Étapes 7, 12 et 13 |
| Livre imprimé relié ≥ 20 pages A4, tutoriel, plan IMRED | Étape 13 |
| Archive WinRAR nommée selon la convention | Étape 13 |

---

## Architecture cible (vue d'ensemble)

```mermaid
flowchart LR
    subgraph Front["Frontend React (Vite)"]
        C[Espace client]
        A[Espace agent]
        D[Tableau de bord admin]
    end
    subgraph Back["Backend FastAPI (Python 3.12)"]
        API[Routes REST]
        WS[WebSocket manager]
        BUS[Bus d'événements]
        SM[Machine à états]
        DB[(SQLite)]
    end
    subgraph NLU["Rasa (Python 3.10)"]
        R[Rasa server :5005]
        ACT[Action server :5055]
        KB[[knowledge_base/faq.json]]
    end

    C & A & D -- REST / Axios --> API
    C & A & D <-- WebSocket --> WS
    API --> BUS
    BUS --> SM
    BUS --> WS
    BUS --> DB
    API -- HTTPX --> R
    R --> ACT
    ACT --> KB
    ACT -- requests --> API
```

**Flux d'un message client :**
1. Le client envoie son message par `POST /api/conversations/{id}/messages` (REST). Le WebSocket sert à **recevoir** les événements.
2. Le backend persiste le message et publie `message.received`. Si un conseiller est attendu ou présent, le message lui est destiné et Rasa n'est pas appelé.
3. Sinon, le backend appelle Rasa (`POST /webhooks/rest/webhook`, `sender` = `conversation-{id}`), puis lit l'intention et la confiance dans le tracker (`GET /conversations/{id}/tracker`).
4. Rasa classe l'intention ; si besoin, il exécute une action personnalisée (FAQ JSON, suivi de commande, escalade).
5. Le backend publie `nlu.understood`, `nlu.low_confidence` ou `escalation.requested`, persiste les réponses du bot et publie un `message.sent` par réponse.
6. Les abonnés du bus écrivent le journal, poussent l'événement en WebSocket, appliquent la machine à états (qui publie `conversation.state_changed`, et `conversation.escalated` à l'entrée en attente d'un conseiller) et affectent un agent (RM2).

---

## Étape 1 – Initialisation du projet

**Objectif :** disposer d'un monorepo opérationnel où chaque service démarre (même vide).

1. **Dépôt Git**
   - `git init`, branche `main`, puis branche `develop`. Convention : une branche `feat/<sujet>` par fonctionnalité, fusion dans `develop`, puis `main` au gel.
   - Créer le dépôt GitHub (privé) et ajouter le binôme comme collaborateur.
   - `.gitignore` : `.venv/`, `__pycache__/`, `node_modules/`, `dist/`, `rasa/models/`, `rasa/results/`, `backend/db/*.sqlite` (la base est régénérée par le seed et jointe à l'archive), `.env`.
   - Messages de commit au format Conventional Commits (`feat:`, `fix:`, `docs:`, `test:`, `chore:`).
2. **Projet Rasa** (`rasa/`, Python **3.10**, obligatoire pour Rasa 3.x)
   - `uv python install 3.10`
   - `cd rasa && uv init --python 3.10 --no-workspace`
   - `uv add "rasa>=3.6,<3.7" "setuptools<70"` (Rasa SDK est inclus ; les actions appellent le backend avec `requests`, déjà fourni par Rasa)
   - `uv run rasa init --no-prompt` puis réorganiser selon la structure cible.
   - Vérifier : `uv run rasa train` puis `uv run rasa shell`.
3. **Projet backend** (`backend/`, Python **3.12**)
   - `cd backend && uv init --python 3.12 --no-workspace`
   - `uv add "fastapi[standard]" pydantic-settings sqlalchemy alembic httpx pyjwt "pwdlib[argon2]" tzdata` (`fastapi[standard]` apporte uvicorn et la validation des emails)
   - `uv add --dev pytest pytest-cov ruff` (les tests asynchrones utilisent le plugin `anyio` livré avec FastAPI)
   - Créer `app/main.py` avec un endpoint `GET /health`.
   - Vérifier : `uv run uvicorn app.main:app --reload` et ouvrir `http://localhost:8000/docs`.
4. **Projet frontend** (`frontend/`)
   - `npm create vite@latest frontend -- --template react-ts`
   - Installer Tailwind CSS et initialiser shadcn/ui (`npx shadcn@latest init`).
   - `npm i react-router @tanstack/react-query @tanstack/react-table zustand axios react-hook-form zod @hookform/resolvers lucide-react sonner recharts`
   - `npm i -D vitest @testing-library/react @testing-library/jest-dom jsdom`
   - Vérifier : `npm run dev` sur `http://localhost:5173`.
5. **Fichiers racine** : `.env.example`, `docker-compose.yml` et `README.md` (faits). **À venir :** `Makefile` avec `reset-demo` (tâche 3.11).
6. **Compatibilité livrable (fait)** : `uv export --frozen --no-hashes --no-dev --no-emit-project -o requirements.txt` dans `rasa/` et `backend/` (le cahier cite `requirements.txt`) ; à relancer après chaque changement de `uv.lock`.

**Critère de fin :** les trois services démarrent, premier commit poussé sur GitHub.

---

## Étape 2 – Analyse et conception

**Objectif :** figer le périmètre et produire les diagrammes qui alimenteront la partie *Méthodes* du livre.

1. **Acteurs**
   - *Client* : pose des questions, suit une commande, demande un humain, évalue la conversation.
   - *Chatbot* : comprend, répond via la FAQ JSON, exécute des actions, escalade.
   - *Agent* : reçoit les escalades, prend en charge, répond, clôture.
   - *Administrateur* : consulte le journal et les statistiques, gère les comptes et la disponibilité des agents. (L'édition de la FAQ depuis l'interface, prévue en « Could », n'a pas été réalisée.)
2. **Domaine métier choisi** : le service client de **Tsenako**, boutique en ligne fictive à Antananarivo (livraison, commandes, retours, paiement, compte, horaires). Voir `conception/domaine-metier.md`.
3. **Règles métier** (version finale dans `conception/domaine-metier.md`)
   - RM1 : une conversation est escaladée si le message n'est pas compris **deux fois de suite**, si le client le demande explicitement, ou s'il fait une réclamation.
   - RM2 : une escalade est affectée à l'agent disponible ayant le moins de conversations actives (à égalité, la plus ancienne affectation) ; sinon elle attend dans la file.
   - RM3 : une conversation sans message depuis 15 minutes passe à l'état `ABANDONNEE`, tant que seul l'assistant répond (une demande transmise à un conseiller n'expire pas).
   - RM4 : un client ne peut avoir qu'une seule conversation active à la fois (session).
   - RM5 : chaque transition d'état produit une ligne dans le journal (`conversation_events`).
4. **Diagrammes UML (Mermaid, dans `docs/conception/`)**
   - Cas d'utilisation (client, agent, admin).
   - Diagramme de classes (User, Conversation, Message, Escalation, ConversationEvent, Order).
   - Séquence : parcours d'un message client, question FAQ (`architecture.md`).
   - Séquence : escalade après deux incompréhensions (`evenements.md`).
   - Le suivi de commande est décrit par le texte d'`architecture.md` (jeton `orders:read`) plutôt que par une séquence dédiée.
   - **États-transitions de la conversation** (le diagramme central du projet, voir étape 5).
   - Diagramme d'architecture et catalogue des événements.
5. **Modèle de données** (tables : `users`, `orders`, `conversations`, `messages`, `escalations`, `conversation_events`).
6. **Catalogue des intentions** (première version, voir étape 3).

**Livrables :** `docs/conception/*.md` avec les diagrammes Mermaid, à exporter en PNG pour le livre.

---

## Étape 3 – Configuration de Rasa (NLU)

**Objectif :** le bot comprend les demandes courantes du domaine.

> Référence détaillée : [`docs/conception/intentions.md`](conception/intentions.md).

1. **Intentions** (10 à 15 exemples au départ ; de 15 à 60 depuis la mesure de la tâche 3.5)
   - `greet`, `goodbye`, `thank`, `affirm`, `deny`
   - `ask_faq` (questions couvertes par la base JSON : livraison, commande, retour, paiement, compte, horaires)
   - `ask_order_status`, `inform` (réponse au formulaire : numéro de commande, email)
   - `request_human`
   - `complain` (mécontentement, déclencheur d'escalade)
   - `out_of_scope`
2. **Entités** : `order_id` (regex, ex. `CMD-\d{5}`), `email` (regex), `faq_topic` (lookup table).
3. **Slots** : `order_id`, `email`, `faq_topic`, `fallback_count` (float), `escalated` (bool).
4. **Réponses** (`utter_*`) : accueil, au revoir, remerciement, demande de reformulation, confirmation d'escalade, demande du numéro de commande.
5. **`config.yml`**
   - Pipeline : `WhitespaceTokenizer`, `RegexFeaturizer`, `LexicalSyntacticFeaturizer`, `CountVectorsFeaturizer` (mots + `char_wb` 1–4), `DIETClassifier` (100 époques), `EntitySynonymMapper`, `FallbackClassifier` (threshold 0.4, ambiguity_threshold 0.1), puis le composant maison `UnknownWordsFallback` (`rasa/components/unknown_words.py`) : un message sans aucun mot connu devient `nlu_fallback`.
   - Policies : `MemoizationPolicy`, `RulePolicy` (`core_fallback_threshold` 0.3), `TEDPolicy` (max_history 5).
   - Langue : `fr`.
6. **Base de connaissances JSON** – `knowledge_base/faq.json` (exigence du cahier) :
   ```json
   {
     "$schema": "./faq.schema.json",
     "version": "1.1.0",
     "language": "fr",
     "topics": { "livraison": "Livraison", "commande": "Commande", "...": "..." },
     "entries": [
       {
         "id": "livraison-delais",
         "topic": "livraison",
         "questions": ["Quels sont les délais de livraison ?", "Mon colis arrive quand ?"],
         "answer": "À Antananarivo et en périphérie, la livraison se fait sous 24 à 48 h après l'expédition. En province, comptez 3 à 7 jours ouvrés selon la ville.",
         "keywords": ["délai", "délais", "jours", "colis"]
       }
     ]
   }
   ```
   Objectif : au moins 20 entrées sur 5–6 thèmes. Réalisé : **30 entrées sur 6 thèmes**, validées par `faq.schema.json`.
7. **`endpoints.yml`** : `action_endpoint` → `http://localhost:5055/webhook`.
8. **`credentials.yml`** : activer le canal `rest`.

**Critère de fin :** `rasa train` sans erreur, `rasa shell nlu` classe correctement les exemples de test.

---

## Étape 4 – Gestion des dialogues

**Objectif :** des conversations cohérentes et prévisibles.

1. **Rules** (`data/rules.yml`)
   - Salutation → `utter_greet`.
   - `ask_faq` → `action_answer_faq`.
   - `request_human` → `action_escalate` ; `complain` → `utter_sorry` puis `action_escalate`.
   - `nlu_fallback` → `action_handle_fallback`.
   - Activation / soumission du formulaire `order_status_form`.
2. **Forms**
   - `order_status_form` : slot requis `order_id` ; validation via `validate_order_status_form` (format + existence via backend).
3. **Stories** (`data/stories.yml`) : parcours heureux (FAQ puis remerciement), suivi de commande, double incompréhension menant à une escalade, plainte menant à une escalade.
4. **Tests de conversation** : `tests/test_stories.yml` couvrant chaque parcours.

**Critère de fin :** `rasa test` passe sur les stories de test ; démonstration en `rasa shell`.

---

## Étape 5 – Gestion des événements et des états

**Objectif :** rendre l'aspect *événementiel* explicite et démontrable (c'est le cœur de la note).

### 5.1 Événements Rasa (à étudier et documenter)
`UserUttered`, `BotUttered`, `SlotSet`, `ActionExecuted`, `ActiveLoop`, `ConversationPaused`, `SessionStarted` (utilisés) ; `FollowupAction` et `ConversationResumed` (étudiés, non utilisés). Montrer dans le livre comment le tracker est une **suite d'événements** (event sourcing).

### 5.2 Bus d'événements applicatif (backend)
Implémenter un bus *publish/subscribe* asynchrone (pattern Observer) dans `backend/app/events/` :

Catalogue complet (émetteur, données, abonnés, transition, diffusion WebSocket) : [`docs/conception/evenements.md`](conception/evenements.md).

Événements : `session.started`, `message.received`, `message.sent`, `nlu.understood`, `nlu.low_confidence`, `escalation.requested`, `conversation.state_changed`, `conversation.escalated`, `agent.assigned`, `agent.availability_changed`, `conversation.closed`, `feedback.submitted`, `session.timeout`.

### 5.3 Machine à états métier

Diagramme d'états et table des transitions de référence : [`docs/conception/etats-conversation.md`](conception/etats-conversation.md).

- Implémenter la table des transitions autorisées (`TRANSITIONS: dict[State, dict[EventType, State]]`).
- Toute transition interdite lève une exception `InvalidTransition` (testée unitairement).
- Chaque transition publie `conversation.state_changed` et écrit dans `conversation_events`.

**Critère de fin :** tests unitaires de la machine à états verts, diagramme d'états final dans `docs/conception/`.

---

## Étape 6 – Actions personnalisées (Rasa SDK)

**Objectif :** le bot exécute de la logique métier.

| Action | Rôle |
|---|---|
| `action_answer_faq` | Charge `faq.json` (en cache), filtre par thème si l'entité `faq_topic` est présente, puis note chaque entrée : mots-clés trouvés + recouvrement avec ses questions. Une question posée mot pour mot (bouton) désigne directement son entrée. Score trop faible : propose les questions du thème, ou les thèmes et « Parler à un conseiller », en boutons. |
| `validate_order_status_form` | Vérifie le format de `order_id` et son existence via `GET /api/orders/{id}`. |
| `action_order_status` | Récupère le statut de la commande auprès du backend et le formate. |
| `action_handle_fallback` | Compte les `nlu_fallback` consécutifs dans le tracker ; au 1er, demande une reformulation ; au 2e, escalade elle-même (même effet qu'`action_escalate`). |
| `action_escalate` | Envoie `utter_escalated` et un **message custom** `{"type": "escalation", "reason": "request_human" \| "complaint"}`, met `escalated` à vrai, puis `ConversationPaused()`. |
| `action_session_start` | Remet les slots à zéro (`escalated`, `fallback_count`) sans message : l'accueil vient du backend, qui envoie `/greet` à l'ouverture. |

- Appel du backend dans `actions/orders.py` avec `requests` (timeout 4 s, erreurs → « je ne peux pas consulter vos commandes »), authentifié par le jeton `orders_token` de 2 minutes que le backend joint à chaque message.
- Tests unitaires des actions avec un `Tracker` et un `CollectingDispatcher` simulés.

**Critère de fin :** les 3 scénarios (FAQ, commande, escalade) fonctionnent en `rasa shell` avec l'action server lancé.

---

## Étape 7 – Développement du backend (FastAPI)

**Objectif :** une API qui orchestre les conversations et persiste tout.

> **Ordre de réalisation :** l'authentification (7.0) est développée **en premier**, avant Rasa (sprint 1, vendredi 27), car le rôle de l'utilisateur connecté conditionne les routes, les pages, les salles WebSocket et l'affectation des escalades. Le reste de l'étape 7 suit au sprint 2.

### 7.0 Authentification et rôles (à faire en premier)

| Élément | Détail |
|---|---|
| Rôles | `client`, `agent`, `admin` (enum `UserRole`) |
| Hash des mots de passe | `pwdlib` avec argon2 |
| Jeton | JWT signé HS256 (PyJWT), contenu : `sub` (id), `role`, `exp` (8 h). Secret dans `JWT_SECRET` |
| `POST /api/auth/register` | Inscription **réservée aux clients** (le rôle est forcé à `client`) |
| `POST /api/auth/login` | Email + mot de passe → `{ access_token, token_type, user }` |
| `GET /api/auth/me` | Profil de l'utilisateur connecté |
| `POST /api/admin/users` | Création d'un compte par l'admin (l'interface propose agent ou admin ; les clients s'inscrivent eux-mêmes) |
| `GET /api/admin/users`, `PATCH /api/admin/users/{id}` | Liste des comptes ; désactivation / réactivation (admin) |
| `PATCH /api/admin/users/{id}/availability` | Disponibilité d'un conseiller réglée par l'admin (RM2) |
| Dépendances | `get_current_user` (lit le header `Authorization: Bearer`), `require_role(UserRole.AGENT, UserRole.ADMIN)`, `get_order_reader` (accepte aussi le jeton `orders:read` de Rasa) |
| WebSocket | Token passé en paramètre (`/ws?token=...`), validé à la connexion. Le rôle détermine les salles rejointes |
| Seed | Comptes de démo pour chaque rôle (au moins 10 utilisateurs), listés dans le README |

**Matrice des autorisations (extrait) :**

| Action | client | agent | admin |
|---|---|---|---|
| Ouvrir une conversation, écrire au bot | ✅ (les siennes) | — | — |
| Terminer sa conversation tant que seul l'assistant répond | ✅ | — | — |
| Évaluer une conversation résolue | ✅ | — | — |
| Voir la file des escalades | — | ✅ | ✅ |
| Prendre en charge une escalade, répondre au client | — | ✅ | — |
| Clôturer une conversation | — | ✅ (les siennes) | ✅ (depuis le journal) |
| Consulter le journal et les statistiques | — | — | ✅ |
| Gérer les comptes et la disponibilité des agents | — | — | ✅ |

**Hors périmètre (documenté dans la partie *Évaluation*) :** OAuth/SSO, refresh tokens, réinitialisation du mot de passe, vérification par email.

**Tests :** inscription, connexion (succès et échec), jeton expiré ou invalide, accès refusé (403) pour chaque rôle non autorisé.

### 7.1 Reste du backend

1. **Configuration** : `app/core/config.py` (pydantic-settings, lit le `.env` de la racine ; liste des variables dans `.env.example`).
2. **Base de données** : SQLAlchemy 2.0 (style `Mapped[]`), session par requête, SQLite avec `PRAGMA foreign_keys=ON`.
3. **Modèles**
   - `User` (id, nom, email unique, `password_hash`, rôle `client|agent|admin`, `is_available`, `is_active`, created_at)
   - `Order` (id `CMD-xxxxx`, client_id, statut, montant, dates)
   - `Conversation` (id, client_id, agent_id, état, fallback_count, satisfaction, started_at, last_activity_at, ended_at) ; RM4 garanti par un index unique partiel
   - `Message` (id, conversation_id, sender `client|bot|agent|system`, contenu, intent, confidence, buttons JSON, created_at)
   - `Escalation` (id, conversation_id, raison, statut `en_attente|affectee|resolue`, agent_id, timestamps)
   - `ConversationEvent` (id, conversation_id, type, actor_role, actor_id, payload JSON, created_at) → **journal des conversations**
4. **Migrations Alembic** : 3 migrations (utilisateurs ; commandes, conversations, messages, escalades, journal ; boutons des messages), `alembic upgrade head`.
5. **Schémas Pydantic** : `*Read` pour chaque ressource, et un schéma d'écriture par action (`RegisterRequest`, `MessageCreate`, `FeedbackCreate`, `AvailabilityUpdate`, `UserActiveUpdate`, `AdminUserCreate`).
6. **Services** : `conversation_service`, `message_service`, `escalation_service`, `order_service`, `user_service`, `stats_service`, `rasa_client` (HTTPX async), `session_watcher` ; la machine à états est dans `app/domain/state_machine.py`.
7. **Routes** (préfixe `/api`, toutes protégées par `get_current_user` / `require_role` sauf `register` et `login`)
   - `POST /auth/register`, `POST /auth/login`, `GET /auth/me` (voir 7.0)
   - `POST /conversations` (ouvre ou reprend, RM4), `GET /conversations/active`, `GET /conversations?state=`, `GET /conversations/{id}`
   - `POST /conversations/{id}/messages`, `GET /conversations/{id}/messages`
   - `POST /conversations/{id}/close`, `POST /conversations/{id}/feedback`
   - `GET /escalations?status=&agent_id=`, `GET /escalations/{id}`, `POST /escalations/{id}/take`
   - `GET /agents` (admin), `PATCH /agents/me/availability` (agent)
   - `GET /orders` (« Mes commandes »), `GET /orders/{id}` (utilisé aussi par Rasa)
   - `POST /admin/users`, `GET /admin/users`, `PATCH /admin/users/{id}`, `PATCH /admin/users/{id}/availability`
   - `GET /admin/conversations/{id}/events` (journal), `GET /admin/stats?days=`
   - Hors `/api` : `GET /health`, WebSocket `/ws?token=`
8. **Seed** : `scripts/seed.py` → **au moins 10 enregistrements par table** (exigence du cahier) : 13 comptes, 16 commandes, 17 conversations rejouées par `scripts/replay.py`. Export `db/schema.sql` par `scripts/export_schema.py` ; `db/chatbot.sqlite` est généré (non versionné).
9. **Swagger** : décrire les routes (tags, exemples) pour une documentation OpenAPI propre.

**Critère de fin :** toutes les routes testables depuis `/docs`, base initialisée et peuplée.

---

## Étape 8 – Sessions et escalades

**Objectif :** des conversations persistantes et une escalade complète de bout en bout.

1. **Sessions**
   - Identifiant de conversation = `sender_id` Rasa → contexte Rasa isolé par client.
   - Reprise de la conversation active à la reconnexion (RM4).
   - Tâche de fond (`asyncio`, toutes les 60 s) qui détecte l'inactivité et publie `session.timeout` (RM3).
   - Option non réalisée : `tracker_store` SQL de Rasa. Les trackers restent en mémoire ; si le backend escalade sans que Rasa le sache (tracker reparti de zéro), il remplace la réponse de Rasa par le message d'escalade.
2. **Pipeline d'un message** (`message_service.handle_client_message`) : persister → publier `message.received` → appeler Rasa → lire l'intention dans le tracker et le message `custom` d'escalade → publier `nlu.understood`, `nlu.low_confidence` ou `escalation.requested` → persister les réponses et publier `message.sent` → « au revoir » : clôture par le bot. `conversation.escalated` est publié par la machine à états.
3. **Si la conversation est en `EN_ATTENTE_AGENT` ou `EN_COURS_AGENT`**, le message n'est **pas** envoyé à Rasa : il est destiné au conseiller.
4. **Escalade** : création d'une `Escalation`, affectation automatique (RM2) ou manuelle par un agent, publication de `agent.assigned`.
5. **Clôture** par l'agent (ou par le client tant que seul l'assistant répond), puis demande de satisfaction (note de 1 à 5). Pas de retour au bot dans la même conversation : la suivante repart avec un nouveau tracker Rasa.
6. **Journal** : chaque événement du bus est persisté dans `conversation_events`.

**Critère de fin :** scénario complet *client → bot → escalade → agent → clôture* rejouable, avec journal consultable.

---

## Étape 9 – Développement du frontend (React)

**Objectif :** trois espaces utilisables et responsive.

1. **Socle et authentification (sprint 1, avec l'étape 7.0)**
   - React Router : `/` (landing publique), `/login`, `/register`, `/client` et `/client/conversations/:id`, `/agent` et `/agent/conversations/:id`, `/admin`, `/admin/journal`, `/admin/journal/:id`, `/admin/users`, et une page de profil par rôle (`/client/profile`, `/agent/profile`, `/admin/profile`) ; après connexion, redirection vers l'espace du rôle.
   - `authStore` Zustand persistant (token + utilisateur), action `logout`.
   - Client Axios (`lib/api.ts`) avec intercepteur : ajout du header `Authorization`, déconnexion automatique sur 401.
   - Pages connexion et inscription (React Hook Form + Zod).
   - Composant `<ProtectedRoute roles={["agent", "admin"]}>` : redirige vers `/login` si non connecté, vers l'espace du rôle si non autorisé.
   - Un layout par rôle (navigation différente), `QueryClientProvider`, thème shadcn/ui.
2. **Espace client** (`/client`)
   - Fenêtre de chat : bulles client/bot/agent, horodatage (`Intl.DateTimeFormat`), indicateur « en train d'écrire » (conseiller) et « l'assistant répond ».
   - Boutons de suggestions rapides (thèmes FAQ), bouton « Parler à un conseiller ».
   - Bandeau d'état de la conversation (bot / en attente d'agent / avec un agent / clôturée).
   - Note de satisfaction de 1 à 5 en fin de conversation (formulaire simple à boutons radio).
   - Menu : « Nouvelle conversation », « Mes commandes » (bouton « Suivre »), historique des conversations (anciennes en lecture seule).
3. **Espace agent** (`/agent`)
   - File des escalades en attente (mise à jour en temps réel), bouton « Prendre en charge ».
   - Vue conversation avec l'historique complet (bot inclus) et zone de réponse, bouton « Clôturer ».
   - Bascule disponible / indisponible.
4. **Tableau de bord admin** (`/admin`)
   - Tableau de bord : « En ce moment » (file, affectées, avec l'assistant), activité sur 7 ou 30 jours, taux d'escalade, résolution par le bot, attente moyenne, satisfaction, intentions fréquentes, motifs d'escalade, équipe.
   - **Journal des conversations** : liste filtrable plus une chronologie des événements d'une conversation.
   - Gestion des utilisateurs : liste, création d'agents et d'admins, désactivation / réactivation, disponibilité des conseillers.
   - Éditeur de la base FAQ JSON : option « Could » non réalisée.
5. **Qualité** : schémas Zod pour les formulaires, types TypeScript pour les données de l'API, gestion des états de chargement et d'erreur, icônes Lucide, mise en page mobile.

**Critère de fin :** les trois espaces fonctionnent sur l'API réelle.

---

## Étape 10 – Communication en temps réel (WebSocket)

**Objectif :** zéro rechargement de page.

1. **Backend** : `ws/manager.py` (`ConnectionManager` avec salles par conversation et par rôle), endpoint `GET /ws?token=...`.
2. **Protocole JSON** :
   ```json
   { "type": "message.sent", "conversation_id": 12, "data": { ... }, "ts": "2026-11-29T10:12:00Z" }
   ```
   Types côté client → serveur : `typing.start`, `typing.stop`, `conversation.join`, `conversation.leave`, `ping` ; `message.send` est accepté par le serveur mais l'interface envoie ses messages en REST.
   Types serveur → client : tous les événements du bus pertinents (voir 5.2).
3. **Abonné WebSocket** au bus : chaque événement publié est diffusé aux salles concernées.
4. **Frontend** : hook `useWebSocket` (reconnexion automatique avec backoff exponentiel, `ping` régulier), mise à jour du cache TanStack Query à réception ; après une coupure, la conversation est relue en REST (pas de file d'envoi hors ligne).
5. **Notifications** : toast pour le conseiller quand une conversation lui est affectée ; côté client, la ligne « … a rejoint la conversation » et le bandeau d'état changent en direct.

**Critère de fin :** deux navigateurs (client et agent) dialoguent en direct ; l'admin voit le journal se remplir en direct.

---

## Étape 11 – Tests et validation

| Niveau | Outil | Contenu minimal |
|---|---|---|
| NLU Rasa | `rasa test nlu` | Validation croisée, matrice de confusion (à mettre dans le livre) |
| Dialogues Rasa | `rasa test core` | `tests/test_stories.yml` |
| Actions | Pytest | FAQ (match / no match), validation commande, escalade |
| Machine à états | Pytest | Toutes les transitions valides et une transition invalide |
| Bus d'événements | Pytest | Publication, abonnés multiples, erreurs isolées |
| Authentification | Pytest + `TestClient` | Inscription, connexion, jeton invalide/expiré, 403 par rôle |
| API | Pytest + `TestClient` | CRUD, pipeline d'un message (Rasa simulé), escalade |
| WebSocket | Pytest | Connexion, diffusion d'un événement |
| Frontend | Vitest + Testing Library | Composants de chat, « Mes commandes », règles d'affichage (modèles), client WebSocket |
| Bout en bout | Pytest (`test_end_to_end.py`) + manuel | Scénario client → bot → escalade → agent → clôture (`docs/tests/test-integration-sprint2.md`), captures dans `captures/` |

- Mesures pour le livre : temps de réponse moyen du bot, précision NLU, nombre de tests et couverture.
- Corriger les bugs bloquants ; noter les limites restantes pour la partie *Évaluation*.

---

## Étape 12 – Déploiement et documentation (Docker, README et captures faits ; démo à venir, tâche 3.11)

1. **Docker** (fait) : `rasa/Dockerfile` (image `rasa/rasa:3.6.20`, modèle entraîné pendant le build), `rasa/Dockerfile.actions` (`rasa/rasa-sdk:3.6.2` + `requests`), `backend/Dockerfile` (Python 3.12 + uv ; migrations puis `seed --if-empty` au démarrage), `frontend/Dockerfile` (build Vite + nginx).
2. **`docker-compose.yml`** (fait) : services `rasa`, `actions`, `backend`, `frontend` ; volume nommé `backend-db` pour SQLite, `knowledge_base/` monté en lecture seule dans `actions` et `backend` ; `rasa/endpoints.docker.yml` pointe vers `http://actions:5055/webhook`.
3. **README.md** (fait) : prérequis, installation **avec et sans Docker**, entraînement du modèle, seed, lancement, comptes de démo, ports, dépannage.
4. **Documentation technique** (faite) : `docs/conception/` (architecture, événements, machine à états…), Swagger sur `/docs`, résultats de tests dans `docs/tests/`.
5. **`captures/`** (fait) : les écrans clés du parcours (accueil, connexion, inscription, conversation côté agent, tableau de bord admin), de `01-accueil.jpg` à `05-admin-tableau-de-bord.jpg`.
6. **Démo** (à venir, tâche 3.11) : scénario chronométré (5–10 min), comptes prêts, base réinitialisable (`make reset-demo`).

---

## Étape 13 – Livre IMRED et livraison (en parallèle dès l'étape 2)

1. **Livre** (≥ 20 pages A4, tutoriel pas à pas)
   - **I – Introduction** : contexte, problématique métier, objectifs, périmètre, public cible, outils.
   - **M – Méthodes** : architecture, diagrammes UML, **modélisation des événements** (catalogue et machine à états), technologies et justification des choix, plan de tests.
   - **R – Résultats** : fonctionnalités, captures commentées, extraits de code clés (bus, machine à états, action FAQ, WebSocket), résultats de tests, performances.
   - **E – Évaluation** : difficultés, limites, améliorations, comparaison avec l'existant (Zendesk, Intercom, Crisp…).
   - **D – Conclusion** : bilan, apports pédagogiques, perspectives, bibliographie, annexes (manuel d'installation, glossaire).
   - Section **« Prérequis / Environnement de test »** : application de lecture (nom et version exacte, par exemple Adobe Acrobat Reader ou un navigateur web), OS cible, étapes d'ouverture et de test du tutoriel.
2. **Export PDF**, puis **impression et reliure** (le 3 décembre au plus tard).
3. **Archive WinRAR** :
   ```
   Groupe 8-M1 EN Chatbot d'assistance client événementiel.rar
   ├── Groupe 8-M1 EN Chatbot d'assistance client événementiel-code/
   │   (code source, configs, requirements.txt, BDD initiale, README, captures/)
   └── Groupe 8-M1 EN Chatbot d'assistance client événementiel-livre/
       (livre au format PDF)
   ```
   Exclure `node_modules/`, `.venv/` et `rasa/models/`, ou inclure le modèle entraîné si sa taille est raisonnable.
4. **Vérification finale** : décompresser l'archive sur une machine propre et suivre le README de bout en bout.

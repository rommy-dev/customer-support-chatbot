# Étapes détaillées de réalisation

**Projet 8 – Chatbot d'assistance client événementiel**
Cours : Programmation Événementielle – M1-EN 2026
Dépôt : **vendredi 04 décembre 2026, 12h00–16h00, Bureau Anktaso** (présence des deux membres obligatoire)
Gel du code : **mercredi 02 décembre 2026 au soir**

> Voir aussi : [02-structure-projet.md](02-structure-projet.md) et [03-sprints.md](03-sprints.md).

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
    ACT -- HTTPX --> API
```

**Flux d'un message client :**
1. Le client envoie un message via WebSocket (ou `POST /api/conversations/{id}/messages`).
2. Le backend persiste le message et publie `message.received`.
3. Le backend appelle Rasa (`POST /webhooks/rest/webhook`, `sender` = id de conversation).
4. Rasa classe l'intention ; si besoin, il exécute une action personnalisée (FAQ JSON, suivi de commande, escalade).
5. Le backend reçoit les réponses, les persiste, publie `message.sent` puis éventuellement `conversation.escalated`.
6. Les abonnés du bus mettent à jour la machine à états, écrivent le journal et poussent l'événement en WebSocket aux clients concernés.

---

## Étape 1 – Initialisation du projet

**Objectif :** disposer d'un monorepo opérationnel où chaque service démarre (même vide).

1. **Dépôt Git**
   - `git init`, branche `main`, puis branche `develop`. Convention : une branche `feat/<sujet>` par fonctionnalité, fusion dans `develop`, puis `main` au gel.
   - Créer le dépôt GitHub (privé) et ajouter le binôme comme collaborateur.
   - `.gitignore` : `.venv/`, `__pycache__/`, `node_modules/`, `dist/`, `rasa/models/`, `*.sqlite` (sauf `backend/db/chatbot.sqlite` livré), `.env`.
   - Messages de commit au format Conventional Commits (`feat:`, `fix:`, `docs:`, `test:`, `chore:`).
2. **Projet Rasa** (`rasa/`, Python **3.10**, obligatoire pour Rasa 3.x)
   - `uv python install 3.10`
   - `cd rasa && uv init --python 3.10 --no-workspace`
   - `uv add "rasa==3.6.*" "rasa-sdk==3.6.*" httpx`
   - `uv run rasa init --no-prompt` puis réorganiser selon la structure cible.
   - Vérifier : `uv run rasa train` puis `uv run rasa shell`.
3. **Projet backend** (`backend/`, Python **3.12**)
   - `cd backend && uv init --python 3.12 --no-workspace`
   - `uv add fastapi "uvicorn[standard]" pydantic pydantic-settings "pydantic[email]" sqlalchemy alembic httpx pyjwt "pwdlib[argon2]"`
   - `uv add --dev pytest pytest-asyncio`
   - Créer `app/main.py` avec un endpoint `GET /health`.
   - Vérifier : `uv run uvicorn app.main:app --reload` et ouvrir `http://localhost:8000/docs`.
4. **Projet frontend** (`frontend/`)
   - `npm create vite@latest frontend -- --template react-ts`
   - Installer Tailwind CSS et initialiser shadcn/ui (`npx shadcn@latest init`).
   - `npm i react-router-dom @tanstack/react-query zustand axios react-hook-form zod @hookform/resolvers lucide-react date-fns`
   - `npm i -D vitest @testing-library/react @testing-library/jest-dom jsdom`
   - Vérifier : `npm run dev` sur `http://localhost:5173`.
5. **Fichiers racine** : `README.md` (squelette), `.env.example`, `Makefile` (cibles `dev`, `train`, `test`, `seed`), `docker-compose.yml` (squelette).
6. **Compatibilité livrable** : prévoir `uv export --no-hashes > requirements.txt` dans `rasa/` et `backend/` (le cahier cite `requirements.txt`).

**Critère de fin :** les trois services démarrent, premier commit poussé sur GitHub.

---

## Étape 2 – Analyse et conception

**Objectif :** figer le périmètre et produire les diagrammes qui alimenteront la partie *Méthodes* du livre.

1. **Acteurs**
   - *Client* : pose des questions, suit une commande, demande un humain, évalue la conversation.
   - *Chatbot* : comprend, répond via la FAQ JSON, exécute des actions, escalade.
   - *Agent* : reçoit les escalades, prend en charge, répond, clôture.
   - *Administrateur* : consulte le journal, les statistiques, gère les agents et la base de connaissances.
2. **Domaine métier choisi** (à fixer dès le départ) : par exemple le service client d'une boutique en ligne fictive (commandes, livraisons, retours, paiements, horaires).
3. **Règles métier** (exemples à valider)
   - RM1 : une conversation est escaladée si la confiance NLU est inférieure à 0,4 **deux fois de suite**, ou si le client le demande explicitement.
   - RM2 : une escalade est affectée à l'agent disponible ayant le moins de conversations actives.
   - RM3 : une conversation sans message depuis 15 minutes passe à l'état `ABANDONNEE`.
   - RM4 : un client ne peut avoir qu'une seule conversation active à la fois (session).
   - RM5 : chaque transition d'état produit une ligne dans le journal (`conversation_events`).
4. **Diagrammes UML (Mermaid, dans `docs/conception/`)**
   - Cas d'utilisation (client, agent, admin).
   - Diagramme de classes (User, Conversation, Message, Escalation, ConversationEvent, Order).
   - Séquence 1 : question FAQ traitée par le bot.
   - Séquence 2 : escalade vers un agent humain.
   - Séquence 3 : suivi de commande (formulaire Rasa + appel backend).
   - **États-transitions de la conversation** (le diagramme central du projet, voir étape 5).
   - Diagramme d'architecture et catalogue des événements.
5. **Modèle de données** (tables : `users`, `orders`, `conversations`, `messages`, `escalations`, `conversation_events`).
6. **Catalogue des intentions** (première version, voir étape 3).

**Livrables :** `docs/conception/*.md` avec les diagrammes Mermaid, rendus en PNG pour le livre.

---

## Étape 3 – Configuration de Rasa (NLU)

**Objectif :** le bot comprend les demandes courantes du domaine.

1. **Intentions** (minimum 10–15 exemples chacune)
   - `greet`, `goodbye`, `thank`, `affirm`, `deny`
   - `ask_faq` (questions couvertes par la base JSON : livraison, retours, paiement, horaires, compte…)
   - `ask_order_status`
   - `request_human`
   - `complain` (mécontentement, déclencheur d'escalade)
   - `out_of_scope`
2. **Entités** : `order_id` (regex, ex. `CMD-\d{5}`), `email` (regex), `faq_topic` (lookup table).
3. **Slots** : `order_id`, `email`, `faq_topic`, `fallback_count` (float), `escalated` (bool).
4. **Réponses** (`utter_*`) : accueil, au revoir, remerciement, demande de reformulation, confirmation d'escalade, demande du numéro de commande.
5. **`config.yml`**
   - Pipeline : `WhitespaceTokenizer`, `RegexFeaturizer`, `LexicalSyntacticFeaturizer`, `CountVectorsFeaturizer` (mots + `char_wb` 1–4), `DIETClassifier` (epochs ≈ 100), `EntitySynonymMapper`, `FallbackClassifier` (threshold 0.4, ambiguity_threshold 0.1).
   - Policies : `MemoizationPolicy`, `RulePolicy`, `TEDPolicy` (max_history 5).
   - Langue : `fr`.
6. **Base de connaissances JSON** – `knowledge_base/faq.json` (exigence du cahier) :
   ```json
   {
     "version": "1.0",
     "entries": [
       {
         "id": "livraison-delai",
         "topic": "livraison",
         "questions": ["Quel est le délai de livraison ?", "Quand vais-je recevoir mon colis ?"],
         "answer": "La livraison prend 3 à 5 jours ouvrés à Antananarivo, 5 à 10 jours en province.",
         "keywords": ["livraison", "délai", "colis", "recevoir"]
       }
     ]
   }
   ```
   Viser au moins **20 entrées** réparties sur 5–6 thèmes.
7. **`endpoints.yml`** : `action_endpoint` → `http://localhost:5055/webhook`.
8. **`credentials.yml`** : activer le canal `rest`.

**Critère de fin :** `rasa train` sans erreur, `rasa shell nlu` classe correctement les exemples de test.

---

## Étape 4 – Gestion des dialogues

**Objectif :** des conversations cohérentes et prévisibles.

1. **Rules** (`data/rules.yml`)
   - Salutation → `utter_greet`.
   - `ask_faq` → `action_answer_faq`.
   - `request_human` → `action_escalate`.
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
`UserUttered`, `BotUttered`, `SlotSet`, `ActionExecuted`, `ActiveLoop`, `FollowupAction`, `ConversationPaused`, `ConversationResumed`, `SessionStarted`. Montrer dans le livre comment le tracker est une **suite d'événements** (event sourcing).

### 5.2 Bus d'événements applicatif (backend)
Implémenter un bus *publish/subscribe* asynchrone (pattern Observer) dans `backend/app/events/` :

| Événement | Émis quand | Abonnés |
|---|---|---|
| `session.started` | Ouverture d'une conversation | Journal, WebSocket (admin) |
| `message.received` | Message client reçu | Journal, machine à états, appel Rasa |
| `message.sent` | Réponse bot/agent envoyée | Journal, WebSocket (client) |
| `nlu.low_confidence` | Confiance < seuil | Machine à états (compteur de fallback) |
| `conversation.state_changed` | Toute transition d'état | Journal, WebSocket (tous) |
| `conversation.escalated` | Escalade déclenchée | Service d'affectation, WebSocket (agents) |
| `agent.assigned` | Agent affecté | Journal, WebSocket (client + agent) |
| `conversation.closed` | Clôture | Journal, statistiques |
| `session.timeout` | Inactivité > 15 min | Machine à états |

### 5.3 Machine à états métier

```mermaid
stateDiagram-v2
    [*] --> NOUVELLE : session.started
    NOUVELLE --> EN_COURS_BOT : message.received
    EN_COURS_BOT --> EN_COURS_BOT : réponse comprise
    EN_COURS_BOT --> CLARIFICATION : nlu.low_confidence
    CLARIFICATION --> EN_COURS_BOT : intention comprise
    CLARIFICATION --> EN_ATTENTE_AGENT : 2e low_confidence
    EN_COURS_BOT --> EN_ATTENTE_AGENT : request_human / complain
    EN_ATTENTE_AGENT --> EN_COURS_AGENT : agent.assigned
    EN_COURS_AGENT --> RESOLUE : agent clôture
    EN_COURS_BOT --> RESOLUE : goodbye
    RESOLUE --> FERMEE : feedback / délai
    EN_COURS_BOT --> ABANDONNEE : session.timeout
    EN_ATTENTE_AGENT --> ABANDONNEE : session.timeout
    FERMEE --> [*]
    ABANDONNEE --> [*]
```

- Implémenter la table des transitions autorisées (`TRANSITIONS: dict[State, dict[EventType, State]]`).
- Toute transition interdite lève une exception `InvalidTransition` (testée unitairement).
- Chaque transition publie `conversation.state_changed` et écrit dans `conversation_events`.

**Critère de fin :** tests unitaires de la machine à états verts, diagramme d'états final dans `docs/conception/`.

---

## Étape 6 – Actions personnalisées (Rasa SDK)

**Objectif :** le bot exécute de la logique métier.

| Action | Rôle |
|---|---|
| `action_answer_faq` | Charge `faq.json` (en cache), recherche la meilleure entrée (mots-clés + similarité simple type TF-IDF ou `difflib`), répond ou déclenche un fallback si le score est trop faible. |
| `validate_order_status_form` | Vérifie le format de `order_id` et son existence via `GET /api/orders/{id}`. |
| `action_order_status` | Récupère le statut de la commande auprès du backend et le formate. |
| `action_handle_fallback` | Incrémente `fallback_count` ; au 1er échec, demande une reformulation ; au 2e, appelle `action_escalate`. |
| `action_escalate` | Renvoie un message de confirmation et un **payload personnalisé** `{"custom": {"event": "escalation_requested", "reason": "..."}}`, puis `ConversationPaused()`. |
| `action_session_start` | Personnalise le démarrage de session (message d'accueil, reset des slots). |

- Client HTTP partagé `actions/backend_client.py` (HTTPX, timeout, gestion d'erreurs).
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
| `POST /api/admin/users` | Création d'un agent ou d'un admin (réservée à l'admin) |
| Dépendances | `get_current_user` (lit le header `Authorization: Bearer`), `require_role("agent", "admin")` |
| WebSocket | Token passé en paramètre (`/ws?token=...`), validé à la connexion. Le rôle détermine les salles rejointes |
| Seed | Comptes de démo pour chaque rôle (au moins 10 utilisateurs), listés dans le README |

**Matrice des autorisations (extrait) :**

| Action | client | agent | admin |
|---|---|---|---|
| Ouvrir une conversation, écrire au bot | ✅ (les siennes) | — | — |
| Voir la file des escalades, prendre en charge, clôturer | — | ✅ | ✅ |
| Consulter le journal et les statistiques | — | — | ✅ |
| Gérer les utilisateurs et la FAQ | — | — | ✅ |

**Hors périmètre (documenté dans la partie *Évaluation*) :** OAuth/SSO, refresh tokens, réinitialisation du mot de passe, vérification par email.

**Tests :** inscription, connexion (succès et échec), jeton expiré ou invalide, accès refusé (403) pour chaque rôle non autorisé.

### 7.1 Reste du backend

1. **Configuration** : `app/core/config.py` (pydantic-settings : `DATABASE_URL`, `RASA_URL`, `FAQ_PATH`, `CORS_ORIGINS`, `JWT_SECRET`, `JWT_EXPIRE_MINUTES`, seuils).
2. **Base de données** : SQLAlchemy 2.0 (style `Mapped[]`), session par requête, SQLite avec `PRAGMA foreign_keys=ON`.
3. **Modèles**
   - `User` (id, nom, email unique, `password_hash`, rôle `client|agent|admin`, `is_available`, `is_active`, created_at)
   - `Order` (id `CMD-xxxxx`, client_id, statut, montant, dates)
   - `Conversation` (id, client_id, agent_id, état, started_at, last_activity_at, ended_at, satisfaction)
   - `Message` (id, conversation_id, sender `client|bot|agent|system`, contenu, intent, confidence, created_at)
   - `Escalation` (id, conversation_id, raison, statut `en_attente|affectee|resolue`, agent_id, timestamps)
   - `ConversationEvent` (id, conversation_id, type, payload JSON, created_at) → **journal des conversations**
4. **Migrations Alembic** : `alembic init`, migration initiale, `alembic upgrade head`.
5. **Schémas Pydantic** : `*Create`, `*Read`, `*Update` pour chaque ressource.
6. **Services** : `conversation_service`, `message_service`, `escalation_service`, `rasa_client` (HTTPX async), `state_machine`, `faq_service` (lecture/édition admin du JSON).
7. **Routes** (préfixe `/api`, toutes protégées par `get_current_user` / `require_role` sauf `register` et `login`)
   - `POST /auth/register`, `POST /auth/login`, `GET /auth/me` (voir 7.0)
   - `POST /conversations`, `GET /conversations/{id}`, `GET /conversations?state=`
   - `POST /conversations/{id}/messages`, `GET /conversations/{id}/messages`
   - `GET /conversations/{id}/events` (journal)
   - `GET /escalations?status=`, `POST /escalations/{id}/assign`, `POST /escalations/{id}/resolve`
   - `GET /orders/{id}` (utilisé par Rasa)
   - `GET /admin/stats`, `GET /faq`, `PUT /faq`
8. **Seed** : `scripts/seed.py` → **au moins 10 enregistrements par table** (exigence du cahier), et export `db/schema.sql` + `db/chatbot.sqlite` initial.
9. **Swagger** : décrire les routes (tags, exemples) pour une documentation OpenAPI propre.

**Critère de fin :** toutes les routes testables depuis `/docs`, base initialisée et peuplée.

---

## Étape 8 – Sessions et escalades

**Objectif :** des conversations persistantes et une escalade complète de bout en bout.

1. **Sessions**
   - Identifiant de conversation = `sender_id` Rasa → contexte Rasa isolé par client.
   - Reprise de la conversation active à la reconnexion (RM4).
   - Tâche de fond (`asyncio`, toutes les 60 s) qui détecte l'inactivité et publie `session.timeout` (RM3).
   - Option : `tracker_store` SQL de Rasa pour persister ses trackers.
2. **Pipeline d'un message** (`message_service.handle_client_message`) : persister → publier `message.received` → appeler Rasa → analyser les réponses (texte et `custom`) → persister → publier `message.sent` → si `escalation_requested`, publier `conversation.escalated`.
3. **Si la conversation est en `EN_COURS_AGENT`**, le message n'est **pas** envoyé à Rasa mais relayé à l'agent.
4. **Escalade** : création d'une `Escalation`, affectation automatique (RM2) ou manuelle par un agent, publication de `agent.assigned`.
5. **Clôture** par l'agent, retour possible au bot (`ConversationResumed` côté Rasa), demande de satisfaction.
6. **Journal** : chaque événement du bus est persisté dans `conversation_events`.

**Critère de fin :** scénario complet *client → bot → escalade → agent → clôture* rejouable, avec journal consultable.

---

## Étape 9 – Développement du frontend (React)

**Objectif :** trois espaces utilisables et responsive.

1. **Socle et authentification (sprint 1, avec l'étape 7.0)**
   - React Router : routes `/login`, `/register`, `/client`, `/agent`, `/admin` ; `/` redirige selon le rôle connecté.
   - `authStore` Zustand persistant (token + utilisateur), action `logout`.
   - Client Axios (`lib/api.ts`) avec intercepteur : ajout du header `Authorization`, déconnexion automatique sur 401.
   - Pages connexion et inscription (React Hook Form + Zod).
   - Composant `<ProtectedRoute roles={["agent", "admin"]}>` : redirige vers `/login` si non connecté, vers l'espace du rôle si non autorisé.
   - Un layout par rôle (navigation différente), `QueryClientProvider`, thème shadcn/ui.
2. **Espace client** (`/client`)
   - Fenêtre de chat : bulles client/bot/agent, horodatage (date-fns), indicateur « en train d'écrire ».
   - Boutons de suggestions rapides (thèmes FAQ), bouton « Parler à un conseiller ».
   - Bandeau d'état de la conversation (bot / en attente d'agent / avec un agent / clôturée).
   - Formulaire de satisfaction en fin de conversation (React Hook Form + Zod).
3. **Espace agent** (`/agent`)
   - File des escalades en attente (mise à jour en temps réel), bouton « Prendre en charge ».
   - Vue conversation avec l'historique complet (bot inclus) et zone de réponse, bouton « Clôturer ».
   - Bascule disponible / indisponible.
4. **Tableau de bord admin** (`/admin`)
   - Indicateurs : conversations du jour, taux d'escalade, taux de résolution par le bot, intentions les plus fréquentes.
   - **Journal des conversations** : liste filtrable plus une chronologie des événements d'une conversation.
   - Éditeur simple de la base FAQ JSON (option si le temps le permet).
5. **Qualité** : schémas Zod pour les données de l'API, gestion des états de chargement et d'erreur, icônes Lucide, mise en page mobile.

**Critère de fin :** les trois espaces fonctionnent sur l'API réelle.

---

## Étape 10 – Communication en temps réel (WebSocket)

**Objectif :** zéro rechargement de page.

1. **Backend** : `ws/manager.py` (`ConnectionManager` avec salles par conversation et par rôle), endpoint `GET /ws?token=...`.
2. **Protocole JSON** :
   ```json
   { "type": "message.sent", "conversation_id": 12, "data": { ... }, "ts": "2026-11-29T10:12:00Z" }
   ```
   Types côté client → serveur : `message.send`, `typing.start`, `typing.stop`, `conversation.join`.
   Types serveur → client : tous les événements du bus pertinents (voir 5.2).
3. **Abonné WebSocket** au bus : chaque événement publié est diffusé aux salles concernées.
4. **Frontend** : hook `useWebSocket` (reconnexion automatique avec backoff, file d'envoi hors ligne), mise à jour du cache TanStack Query et du store Zustand à réception.
5. **Notifications** : toast pour l'agent à chaque nouvelle escalade, et pour le client quand un agent rejoint.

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
| Frontend | Vitest + Testing Library | Composant de chat, formulaire, store |
| Bout en bout | Manuel (checklist) | Les 4 scénarios de démo, avec captures |

- Mesures pour le livre : temps de réponse moyen du bot, précision NLU, nombre de tests et couverture.
- Corriger les bugs bloquants ; noter les limites restantes pour la partie *Évaluation*.

---

## Étape 12 – Déploiement et documentation

1. **Docker** : `rasa/Dockerfile` (image `rasa/rasa:3.6.x` + modèle entraîné), `rasa/Dockerfile.actions` (`rasa/rasa-sdk:3.6.x`), `backend/Dockerfile`, `frontend/Dockerfile` (build Vite + nginx).
2. **`docker-compose.yml`** : services `rasa`, `rasa-actions`, `backend`, `frontend` ; volumes pour SQLite et `knowledge_base/`.
3. **README.md** : prérequis, installation **avec et sans Docker**, entraînement du modèle, seed, lancement, comptes de démo, ports, dépannage.
4. **Documentation technique** : architecture, catalogue des événements, machine à états, API (lien Swagger), plan et résultats de tests.
5. **`captures/`** : captures de chaque fonctionnalité principale (nommées `01-accueil-client.png`, `02-faq.png`, …).
6. **Démo** : scénario chronométré (5–10 min), comptes prêts, base réinitialisable (`make reset-demo`).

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

# Tsenako – Chatbot d'assistance client événementiel

Projet 8 du cours **Programmation Événementielle** (M1-EN 2026), Groupe 8.

**Version 1.0.0** (tag `v1.0.0` sur `main`) : projet terminé.

Tsenako est une boutique en ligne fictive (high-tech, électroménager, maison & déco, prix en Ariary) dont le service client passe d'abord par un assistant automatique :

- l'assistant répond aux **questions fréquentes** à partir d'une **base de connaissances JSON** (`knowledge_base/faq.json`) ;
- il donne le **statut d'une commande** (numéro au format `CMD-12345`) ;
- il **escalade vers un agent humain** sur demande, en cas de réclamation ou après deux incompréhensions ; l'agent disponible le moins chargé est affecté ;
- chaque conversation suit une **machine à états** et chaque événement est inscrit au **journal des conversations**, consultable par les administrateurs ;
- clients, agents et administrateurs reçoivent les mises à jour **en temps réel** (WebSocket).

L'assistant est à domaine fermé (Rasa) : il classe chaque message dans une intention prévue et répond par un texte préparé, une entrée de la FAQ ou une action codée. Ce n'est pas une IA générative.

Côté interface : page de **profil** en lecture seule pour les trois rôles, bouton pour afficher ou masquer les mots de passe, et **confirmation avant la déconnexion**.

---

## Architecture

```
Navigateur (React)  ──HTTP / WebSocket──▶  Backend FastAPI  ──HTTP──▶  Serveur Rasa  ──▶  Serveur d'actions
   :5173                                      :8000                      :5005               :5055
                                          SQLite (journal,                               FAQ JSON + suivi de
                                          sessions, commandes)                           commande via l'API
```

| Application | Rôle | Technologies |
|---|---|---|
| `rasa/` | Compréhension (NLU), dialogues, actions personnalisées | Python 3.10, Rasa Open Source 3.6, Rasa SDK |
| `backend/` | API, bus d'événements, machine à états, sessions, escalade, journal, WebSocket | Python 3.12, FastAPI, SQLAlchemy, Alembic, SQLite |
| `frontend/` | Espaces client, agent et administrateur | React, TypeScript, Vite, Tailwind CSS, shadcn/ui, TanStack Query, Zustand |
| `knowledge_base/` | Base de connaissances de la FAQ | JSON + schéma JSON |

Les deux projets Python sont séparés parce que Rasa 3.6 ne fonctionne qu'avec Python 3.10 et fige des dépendances incompatibles avec FastAPI et Pydantic v2.

---

## Démarrage rapide avec Docker (recommandé)

**Prérequis :** Docker et Docker Compose (Docker Desktop sous Windows et macOS), environ 6 Go d'espace disque. Les images Rasa n'existent qu'en `linux/amd64` : sur un Mac Apple Silicon, Docker passe par l'émulation (plus lent).

```bash
docker compose up --build
```

Le premier build prend plusieurs minutes : il télécharge les images et **entraîne le modèle Rasa**. Au premier démarrage, le backend applique les migrations et remplit la base de démo ; les démarrages suivants gardent les données.

Ouvrir ensuite **http://localhost:5173** et se connecter avec un [compte de démo](#comptes-de-démo).

| Commande | Effet |
|---|---|
| `docker compose up -d --build` | Démarre en arrière-plan |
| `docker compose logs -f backend` | Suit les journaux d'un service (`rasa`, `actions`, `backend`, `frontend`) |
| `docker compose restart actions` | Recharge la FAQ après une modification de `knowledge_base/faq.json` |
| `docker compose down` | Arrête les conteneurs (la base est conservée) |
| `docker compose down -v` | Arrête et **supprime la base** : le prochain démarrage repart des données de démo |

Le fichier `.env` est facultatif avec Docker : s'il existe, `docker-compose.yml` y lit `JWT_SECRET`, `SESSION_TIMEOUT_MINUTES`, etc. Les adresses entre services sont fixées dans `docker-compose.yml`.

Dans l'image Docker, nginx sert l'interface **et** transmet `/api` et `/ws` au backend : le navigateur ne parle qu'au port 5173. Les ports 8000, 5005 et 5055 ne sont ouverts que sur la machine elle-même (`127.0.0.1`).

### Démo sur le réseau local (téléphones, autres PC)

1. **Générer un secret JWT** (la valeur `change-me` d'exemple est publique : sur un réseau partagé, n'importe qui pourrait fabriquer un jeton administrateur). Dans `.env` :

   ```bash
   openssl rand -hex 32
   ```

   puis copier le résultat dans `JWT_SECRET=…` et relancer `docker compose up -d`.
2. **Trouver l'adresse IP de la machine** : `hostname -I` (Linux), `ipconfig` (Windows), `ipconfig getifaddr en0` (macOS).
3. Sur le téléphone, connecté **au même Wi-Fi**, ouvrir `http://<IP>:5173`. Aucun rebuild n'est nécessaire quand l'adresse IP change.

Si la page ne s'ouvre pas depuis le téléphone :
- le Wi-Fi isole peut-être les appareils entre eux (fréquent sur les réseaux publics) : utiliser le partage de connexion du téléphone ou du PC ;
- un pare-feu bloque le port 5173 (sous Windows, autoriser Docker Desktop sur les réseaux privés).

Les mots de passe des comptes de démo étant publiés ci-dessous, avant une démo sur un réseau que l'on ne contrôle pas, changer celui des administrateurs (`DEMO_PASSWORDS` dans `backend/scripts/seed.py`) puis repartir d'une base neuve (`docker compose down -v` puis `docker compose up -d --build`). La page de connexion accepte 5 tentatives par minute et par adresse IP (au-delà : réponse 429).

---

## Installation sans Docker

### Prérequis

- [uv](https://docs.astral.sh/uv/) (installe lui-même Python 3.10 et 3.12 si besoin) ;
- Node.js 20.19 ou plus récent et npm ;
- Git.

Les fichiers `rasa/requirements.txt` et `backend/requirements.txt` (générés par `uv export`) permettent aussi une installation avec `pip` dans deux environnements virtuels séparés (Python 3.10 pour Rasa, 3.12 pour le backend), mais uv reste la méthode de référence.

### 1. Configuration

À la racine du dépôt :

```bash
cp .env.example .env
```

Sous Windows (invite de commandes) : `copy .env.example .env`. Les valeurs par défaut conviennent pour un lancement local ; changer `JWT_SECRET` pour tout usage hors démonstration. La liste des variables et leur rôle sont décrits dans [`docs/02-structure-projet.md`](docs/02-structure-projet.md#variables-denvironnement).

### 2. Rasa : entraînement et serveurs (2 terminaux)

```bash
cd rasa
uv sync
uv run rasa train
uv run rasa run --enable-api --cors "*"
```

Dans un second terminal :

```bash
cd rasa
uv run rasa run actions
```

Le serveur Rasa écoute sur le port 5005, le serveur d'actions sur le port 5055. `rasa train` n'est à relancer qu'après une modification de `data/`, `domain.yml` ou `config.yml`.

### 3. Backend : base de données et API

```bash
cd backend
uv sync
uv run alembic upgrade head
uv run python -m scripts.seed
uv run uvicorn app.main:app --reload
```

`scripts.seed` **vide les tables** puis les remplit avec les données de démo (au moins 10 enregistrements par table) : il sert aussi à revenir à un état de démo propre. La base est créée dans `backend/db/chatbot.sqlite` ; le script SQL de la base initiale est [`backend/db/schema.sql`](backend/db/schema.sql).

### 4. Frontend

```bash
cd frontend
npm install
npm run dev
```

Ouvrir **http://localhost:5173**.

---

## Comptes de démo

Créés par le seed. Les adresses sont fictives : l'application n'envoie aucun email.

| Rôle | Email | Mot de passe | Remarque |
|---|---|---|---|
| Administrateur | `admin-rom@tsenako.mg` | `Admin2026!` | Ny Aina Rommy : journal, statistiques, utilisateurs |
| Administrateur | `admin-suz@tsenako.mg` | `Admin2026!` | Suzanno : mêmes droits |
| Agent | `fanja@tsenako.mg` | `Agent2026!` | Disponible |
| Agent | `tiana@tsenako.mg` | `Agent2026!` | Disponible |
| Agent | `voahirana@tsenako.mg` | `Agent2026!` | Disponible |
| Agent | `mamy@tsenako.mg` | `Agent2026!` | Indisponible |
| Client | `soa.rasoanaivo@exemple.mg` | `Client2026!` | Aucune conversation en cours : accueil du bot |
| Client | `rova.rakoto@exemple.mg` | `Client2026!` | Conversation en cours avec l'assistant |
| Client | `nirina.rabe@exemple.mg` | `Client2026!` | Conversation qui vient de s'ouvrir |
| Client | `toky.ravelo@exemple.mg` | `Client2026!` | L'assistant vient de demander de reformuler |
| Client | `lova.andriamanana@exemple.mg` | `Client2026!` | Conversation en attente d'un agent |
| Client | `haja.ranaivo@exemple.mg` | `Client2026!` | Conversation prise en charge par un agent |
| Client | `miora.rajaonarison@exemple.mg` | `Client2026!` | Compte désactivé (connexion refusée) |

Toutes les dates de démo (comptes, commandes, conversations) sont réparties entre le **27 novembre 2026**, début du projet, et le moment où le seed est lancé (`backend/scripts/timeline.py`).

Les conversations de démo de Rova, Nirina et Toky, où seul l'assistant a répondu, passent à l'état abandonné après 15 minutes d'inactivité (timeout de session) ; relancer le seed les restaure. Un visiteur peut aussi créer son propre compte client depuis la page d'inscription.

**Scénario conseillé :** ouvrir deux navigateurs (ou une fenêtre privée), se connecter en client dans l'un et en agent dans l'autre, puis écrire « je veux parler à un conseiller » côté client : la demande apparaît dans la file de l'agent sans rechargement.

Exemples de messages : « Quels sont les moyens de paiement ? », « Combien coûte la livraison ? », « Je veux suivre ma commande » puis un numéro de « Mes commandes », « Je veux parler à un conseiller ».

---

## Ports et adresses

| Service | Adresse |
|---|---|
| Interface web | http://localhost:5173 (ou `http://<IP>:5173` depuis le réseau local) |
| API (documentation Swagger) | http://localhost:8000/docs |
| WebSocket | ws://localhost:8000/ws |
| Serveur Rasa | http://localhost:5005 |
| Serveur d'actions | http://localhost:5055 |

Avec Docker, l'interface appelle l'API et le WebSocket par le proxy nginx (`http://localhost:5173/api`, `ws://localhost:5173/ws`) ; les ports 8000, 5005 et 5055 ne répondent que depuis la machine elle-même.

---

## Tests

```bash
# Backend : API, pipeline des messages, escalade, WebSocket, machine à états
cd backend && uv run pytest

# Actions Rasa (FAQ, suivi de commande, escalade, détection du charabia)
cd rasa && uv run pytest

# Modèle Rasa : dialogues et compréhension
cd rasa && uv run rasa test core --stories tests/test_stories.yml
cd rasa && uv run rasa test nlu --nlu data --cross-validation --folds 5

# Frontend : tests, lint et build
cd frontend && npm test && npm run lint && npm run build
```

Les résultats commentés sont dans [`docs/tests/`](docs/tests/).

---

## Structure du dépôt

```
customer-support-chatbot/
├── docker-compose.yml   # rasa, actions, backend, frontend
├── .env.example         # Variables d'environnement de référence
├── knowledge_base/      # Base de connaissances JSON (FAQ) et son schéma
├── rasa/                # NLU, dialogues, actions personnalisées (Python 3.10)
├── backend/             # API FastAPI, événements, états, sessions, journal (Python 3.12)
├── frontend/            # Interface web React
├── captures/            # Captures d'écran de l'application
└── docs/                # Conception (UML), planning, résultats de tests
```

L'arborescence détaillée, le modèle de données et les conventions sont dans [`docs/02-structure-projet.md`](docs/02-structure-projet.md).

## Documentation

| Document | Contenu |
|---|---|
| [`docs/conception/architecture.md`](docs/conception/architecture.md) | Composants et parcours d'un message |
| [`docs/conception/evenements.md`](docs/conception/evenements.md) | Catalogue des événements (Rasa, bus interne, WebSocket) |
| [`docs/conception/etats-conversation.md`](docs/conception/etats-conversation.md) | Machine à états d'une conversation |
| [`docs/conception/intentions.md`](docs/conception/intentions.md) | Intentions, entités et slots de l'assistant |
| [`docs/conception/domaine-metier.md`](docs/conception/domaine-metier.md) | Contexte, acteurs et règles métier |
| [`docs/conception/cas-utilisation.md`](docs/conception/cas-utilisation.md), [`classes.md`](docs/conception/classes.md) | Diagrammes UML |
| [`docs/03-sprints.md`](docs/03-sprints.md) | Planning et suivi des sprints |

---

## Dépannage

| Symptôme | Cause probable et solution |
|---|---|
| Le bot répond « Notre assistant est momentanément indisponible » | Le serveur Rasa n'est pas prêt : il met environ 30 secondes à charger le modèle. Vérifier http://localhost:5005/status. |
| `No model found` au lancement de Rasa | Lancer `uv run rasa train` dans `rasa/`. |
| Réponses FAQ ou suivi de commande en erreur | Le serveur d'actions (port 5055) n'est pas lancé, ou le backend n'est pas joignable par les actions (`BACKEND_URL`). |
| `Tables absentes … lancez d'abord alembic upgrade head` | Lancer `uv run alembic upgrade head` dans `backend/` avant le seed. |
| Erreur CORS dans la console du navigateur | Le frontend n'est pas servi sur une origine listée dans `CORS_ORIGINS` (par défaut `http://localhost:5173`). |
| Un client voit une conversation déjà en cours | Comportement normal (reprise de session) : utiliser `soa.rasoanaivo@exemple.mg`, créer un compte, ou relancer le seed. |
| Port déjà utilisé | Arrêter le processus qui occupe le port (5005, 5055, 8000 ou 5173), ou l'autre lancement (Docker ou local). |
| Rasa refuse de s'installer | Rasa 3.6 exige Python 3.10 : `uv sync` le télécharge, sinon utiliser Docker. |

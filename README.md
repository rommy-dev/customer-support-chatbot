# Tsenako — Service client en temps réel avec assistant conversationnel

Application web complète pour le service client d'une boutique en ligne : un assistant répond aux questions courantes et suit les commandes, puis **passe la main à un conseiller humain** avec tout l'historique. Clients, agents et administrateurs sont synchronisés en direct.

**Python · FastAPI · Rasa · React · TypeScript · WebSocket · Docker**

![Page d'accueil de Tsenako](captures/01-accueil.jpg)

> Conçu et développé par **Ny Aina Rommy** ([@rommy-dev](https://github.com/rommy-dev)). Projet académique de Master 1 (Programmation événementielle, 2026), version 1.0.0. La boutique, ses clients et ses commandes sont fictifs.

## Sommaire

[En bref](#en-bref) · [Fonctionnalités](#fonctionnalités) · [Architecture](#architecture) · [Qualité](#qualité-et-limites) · [Lancer le projet](#lancer-le-projet) · [Documentation](#documentation)

## En bref

- **Trois espaces** protégés par rôle : client, conseiller, administrateur.
- **Architecture événementielle** : un bus interne (publication / abonnement) alimente la machine à états, le journal, l'affectation des conseillers et le temps réel.
- **Assistant à domaine fermé** (Rasa) : il reconnaît l'intention puis répond depuis une base de connaissances JSON (30 réponses) ou exécute une action. Ce n'est pas une IA générative.
- **Escalade automatique** sur demande, en cas de réclamation ou après deux incompréhensions, vers le conseiller disponible le moins chargé.
- **Traçabilité** : chaque événement d'une conversation est inscrit dans un journal consultable.

## Fonctionnalités

### Vitrine et authentification

Catalogue de démonstration (sans panier ni paiement), inscription et connexion par jeton JWT, limitation des tentatives de connexion.

<table>
<tr>
<td width="50%" valign="top"><img src="captures/02-catalogue.jpg" alt="Catalogue"><br><sub>Catalogue en Ariary, trois rayons</sub></td>
<td width="50%" valign="top"><img src="captures/03-presentation-assistant.jpg" alt="Présentation de l'assistant"><br><sub>Ce que fait l'assistant, expliqué au visiteur</sub></td>
</tr>
<tr>
<td width="50%" valign="top"><img src="captures/04-connexion.jpg" alt="Connexion"><br><sub>Connexion commune aux trois rôles</sub></td>
<td width="50%" valign="top"><img src="captures/05-inscription.jpg" alt="Inscription"><br><sub>Inscription client</sub></td>
</tr>
</table>

### Espace client : l'assistant

<table>
<tr>
<td width="50%" valign="top"><img src="captures/06-assistant-accueil.jpg" alt="Accueil de l'assistant"><br><sub>Réponses rapides, commandes et historique à portée de main</sub></td>
<td width="50%" valign="top"><img src="captures/07-reponse-faq.jpg" alt="Réponse issue de la FAQ"><br><sub>Question fréquente répondue depuis la base de connaissances</sub></td>
</tr>
<tr>
<td width="50%" valign="top"><img src="captures/08-suivi-commande.jpg" alt="Suivi de commande"><br><sub>Suivi par numéro `CMD-12345`</sub></td>
<td width="50%" valign="top"><img src="captures/09-reformulation.jpg" alt="Demande de reformulation"><br><sub>Message incompris : l'assistant demande de reformuler</sub></td>
</tr>
<tr>
<td width="50%" valign="top"><img src="captures/10-escalade-incomprehension.jpg" alt="Escalade après deux incompréhensions"><br><sub>Deuxième échec : transfert à un conseiller</sub></td>
<td width="50%" valign="top"><img src="captures/11-attente-conseiller.jpg" alt="Attente d'un conseiller"><br><sub>Réclamation : mise en file quand aucun conseiller n'est disponible</sub></td>
</tr>
</table>

### Espace client : après le transfert

<table>
<tr>
<td width="50%" valign="top"><img src="captures/12-client-avec-conseiller.jpg" alt="Échange avec un conseiller"><br><sub>Le conseiller reprend l'échange, sans rien faire répéter</sub></td>
<td width="50%" valign="top"><img src="captures/13-evaluation.jpg" alt="Évaluation"><br><sub>Note de satisfaction à la clôture</sub></td>
</tr>
<tr>
<td width="50%" valign="top"><img src="captures/14-historique.jpg" alt="Historique"><br><sub>Anciennes conversations en lecture seule</sub></td>
<td width="50%" valign="top"><img src="captures/23-profil.jpg" alt="Profil"><br><sub>Profil, présent dans les trois espaces</sub></td>
</tr>
</table>

### Espace conseiller

Interrupteur de disponibilité, file d'attente en direct, conversations en cours et terminées.

<table>
<tr>
<td width="50%" valign="top"><img src="captures/15-agent-file-attente.jpg" alt="File d'attente"><br><sub>La demande apparaît sans recharger la page</sub></td>
<td width="50%" valign="top"><img src="captures/16-agent-conversation.jpg" alt="Conversation côté conseiller"><br><sub>Tout l'échange avec l'assistant est visible</sub></td>
</tr>
<tr>
<td width="50%" valign="top"><img src="captures/17-agent-cloture.jpg" alt="Confirmation de clôture"><br><sub>Clôture avec confirmation</sub></td>
<td width="50%" valign="top"><img src="captures/24-deconnexion.jpg" alt="Confirmation de déconnexion"><br><sub>Déconnexion confirmée, dans tous les espaces</sub></td>
</tr>
</table>

### Espace administrateur

![Tableau de bord administrateur](captures/18-admin-tableau-de-bord.jpg)

Activité, performance de l'équipe, part résolue par l'assistant, satisfaction, intentions et motifs d'escalade.

<table>
<tr>
<td width="50%" valign="top"><img src="captures/19-admin-journal.jpg" alt="Journal des conversations"><br><sub>Journal filtrable par état</sub></td>
<td width="50%" valign="top"><img src="captures/20-admin-chronologie.jpg" alt="Chronologie d'une conversation"><br><sub>Chaque événement, horodaté, avec son auteur</sub></td>
</tr>
<tr>
<td width="50%" valign="top"><img src="captures/21-admin-utilisateurs.jpg" alt="Gestion des utilisateurs"><br><sub>Comptes, disponibilité, activation</sub></td>
<td width="50%" valign="top"><img src="captures/22-admin-nouveau-compte.jpg" alt="Création d'un compte"><br><sub>Création de conseillers et d'administrateurs</sub></td>
</tr>
</table>

### Sur mobile

![Accueil, conversation et menu sur mobile](captures/25-mobile.jpg)

## Architecture

```mermaid
flowchart LR
    SPA["Frontend React"] -- "REST + JWT" --> API["Backend FastAPI"]
    API <-- "WebSocket" --> SPA
    API --> BUS(("Bus d'événements"))
    BUS --> SM["Machine à états"]
    BUS --> LOG["Journal"]
    BUS --> ESC["Affectation"]
    BUS --> PUSH["Diffusion temps réel"]
    API --> DB[("SQLite")]
    API -- "HTTP" --> RASA["Serveur Rasa"]
    RASA --> ACT["Serveur d'actions"]
    ACT --> FAQ[/"faq.json"/]
    ACT -- "commandes" --> API
```

| Dossier | Rôle | Technologies |
|---|---|---|
| `frontend/` | Interfaces des trois rôles | React, TypeScript, Vite, Tailwind CSS, shadcn/ui, TanStack Query, Zustand |
| `backend/` | API, événements, états, sessions, escalade, journal | Python 3.12, FastAPI, SQLAlchemy, Alembic, SQLite |
| `rasa/` | Compréhension, dialogues, actions | Python 3.10, Rasa Open Source 3.6 |
| `knowledge_base/` | Base de connaissances | JSON + schéma JSON |

**Choix techniques**

- Les transitions d'une conversation sont décrites dans une [table unique](backend/app/domain/state_machine.py) : toute transition non prévue est refusée.
- Le navigateur ne parle jamais à Rasa : le backend reste le seul point d'entrée.
- Rasa et le backend sont deux projets Python séparés, car Rasa 3.6 impose Python 3.10 et des dépendances incompatibles avec la pile FastAPI.

Voir le [diagramme d'états](docs/conception/etats-conversation.md) et le [parcours d'un message](docs/conception/architecture.md).

## Qualité et limites

| Vérification | Résultat |
|---|---|
| Tests backend (Pytest) | 310 réussis |
| Tests frontend (Vitest) | 76 réussis |
| Tests des actions Rasa (Pytest) | 55 réussis |
| Dialogues Rasa ([évaluation](docs/tests/test-rasa.md)) | 14 scénarios sur 14 |
| Intentions, validation croisée en 5 plis | F1 de 0,65 à **0,80** après enrichissement des données |

**Limites connues**

- Le score des intentions est probablement un peu optimiste : une partie des exemples ajoutés se ressemblent, et aucun message de vrai client n'a été testé.
- L'assistant ne comprend que le français et les sujets prévus.
- SQLite et un bus d'événements en mémoire : l'application est pensée pour une seule instance.
- Modifier ou annuler une commande reste hors de l'application.
- Pas de démo en ligne : le projet se lance en local.

## Lancer le projet

### Démarrage rapide avec Docker (recommandé)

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

#### Démo sur le réseau local (téléphones, autres PC)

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

### Installation sans Docker

#### Prérequis

- [uv](https://docs.astral.sh/uv/) (installe lui-même Python 3.10 et 3.12 si besoin) ;
- Node.js 20.19 ou plus récent et npm ;
- Git.

Les fichiers `rasa/requirements.txt` et `backend/requirements.txt` (générés par `uv export`) permettent aussi une installation avec `pip` dans deux environnements virtuels séparés (Python 3.10 pour Rasa, 3.12 pour le backend), mais uv reste la méthode de référence.

#### 1. Configuration

À la racine du dépôt :

```bash
cp .env.example .env
```

Sous Windows (invite de commandes) : `copy .env.example .env`. Les valeurs par défaut conviennent pour un lancement local ; changer `JWT_SECRET` pour tout usage hors démonstration. La liste des variables et leur rôle sont décrits dans [`docs/02-structure-projet.md`](docs/02-structure-projet.md#variables-denvironnement).

#### 2. Rasa : entraînement et serveurs (2 terminaux)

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

#### 3. Backend : base de données et API

```bash
cd backend
uv sync
uv run alembic upgrade head
uv run python -m scripts.seed
uv run uvicorn app.main:app --reload
```

`scripts.seed` **vide les tables** puis les remplit avec les données de démo (au moins 10 enregistrements par table) : il sert aussi à revenir à un état de démo propre. La base est créée dans `backend/db/chatbot.sqlite` ; le script SQL de la base initiale est [`backend/db/schema.sql`](backend/db/schema.sql).

#### 4. Frontend

```bash
cd frontend
npm install
npm run dev
```

Ouvrir **http://localhost:5173**.

### Comptes de démo

Créés par le seed. Les adresses sont fictives : l'application n'envoie aucun email.

| Rôle | Email | Mot de passe | Remarque |
|---|---|---|---|
| Administrateur | `admin-rom@tsenako.mg` | `Admin2026!` | Journal, statistiques, utilisateurs |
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

### Ports et adresses

| Service | Adresse |
|---|---|
| Interface web | http://localhost:5173 (ou `http://<IP>:5173` depuis le réseau local) |
| API (documentation Swagger) | http://localhost:8000/docs |
| WebSocket | ws://localhost:8000/ws |
| Serveur Rasa | http://localhost:5005 |
| Serveur d'actions | http://localhost:5055 |

Avec Docker, l'interface appelle l'API et le WebSocket par le proxy nginx (`http://localhost:5173/api`, `ws://localhost:5173/ws`) ; les ports 8000, 5005 et 5055 ne répondent que depuis la machine elle-même.

### Tests

```bash
cd backend && uv run pytest
cd rasa && uv run pytest
cd rasa && uv run rasa test core --stories tests/test_stories.yml
cd rasa && uv run rasa test nlu --nlu data --cross-validation --folds 5
cd frontend && npm test && npm run lint && npm run build
```

<details>
<summary><b>Dépannage</b></summary>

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

</details>

## Documentation

| Document | Contenu |
|---|---|
| [Architecture](docs/conception/architecture.md) | Composants et parcours d'un message |
| [Événements](docs/conception/evenements.md) | Catalogue des événements |
| [Machine à états](docs/conception/etats-conversation.md) | Cycle de vie d'une conversation |
| [Domaine métier](docs/conception/domaine-metier.md) | Acteurs et règles de gestion |
| [Intentions](docs/conception/intentions.md) | Intentions, entités et slots |
| [Cas d'utilisation](docs/conception/cas-utilisation.md), [classes](docs/conception/classes.md) | Diagrammes UML |
| [Structure du projet](docs/02-structure-projet.md) | Arborescence, modèle de données, conventions |
| [Tests](docs/tests/) | Résultats commentés |

## Auteur

**Ny Aina Rommy** — conception, développement et tests · [github.com/rommy-dev](https://github.com/rommy-dev)

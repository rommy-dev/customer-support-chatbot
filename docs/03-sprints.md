# Planification en sprints

**Projet 8 – Chatbot d'assistance client événementiel**

| Jalon                                                                    | Date                                                               |
| ------------------------------------------------------------------------ | ------------------------------------------------------------------ |
| Début                                                                   | Jeudi 26 novembre 2026                                             |
| **Gel du code et du livre (tout terminé)**                        | **Mercredi 02 décembre 2026, 20h00**                        |
| Impression et reliure du livre, archive WinRAR, répétition de la démo | Jeudi 03 décembre 2026                                            |
| **Dépôt (présence des deux membres du groupe)**                 | **Vendredi 04 décembre 2026, 12h00–16h00, Bureau Anktaso** |

**7 jours de travail, 4 sprints courts, 1 seul développeur.** Chaque sprint se termine par une fusion `develop` → `main`, un tag de version et une auto-démo de 10 minutes (enregistrée ou notée dans le livre).

> Avec un seul développeur, les tâches s'enchaînent **dans l'ordre du tableau**. L'ordre a été choisi pour que chaque tâche s'appuie sur la précédente et qu'une version démontrable existe le plus tôt possible.

---

## Workflow Git

### Branches

| Branche            | Rôle                                                      | Créée depuis | Fusionnée dans                   |
| ------------------ | ---------------------------------------------------------- | -------------- | --------------------------------- |
| `main`           | Version stable et démontrable uniquement (fin de sprint)  | —             | —                                |
| `develop`        | Branche d'intégration quotidienne                         | `main`       | `main` (fin de sprint)          |
| `feat/<sujet>`   | Nouvelle fonctionnalité (ex. `feat/rasa-nlu`)           | `develop`    | `develop`                       |
| `fix/<sujet>`    | Correction de bug                                          | `develop`    | `develop`                       |
| `test/<sujet>`   | Ajout de tests                                             | `develop`    | `develop`                       |
| `docs/<sujet>`   | Documentation, livre, diagrammes                           | `develop`    | `develop`                       |
| `chore/<sujet>`  | Configuration, outillage, Docker, dépendances             | `develop`    | `develop`                       |
| `hotfix/<sujet>` | Correction urgente sur `main` (après le gel uniquement) | `main`       | `main` **et** `develop` |

### Cycle d'une tâche

```bash
git switch develop && git pull
git switch -c feat/rasa-nlu
# ... commits au format Conventional Commits (feat:, fix:, docs:, test:, chore:)
git push -u origin feat/rasa-nlu
# Pull Request feat/rasa-nlu → develop sur GitHub (auto-relecture du diff), puis merge
git switch develop && git pull && git branch -d feat/rasa-nlu
```

### Fin de sprint

```bash
git switch main && git pull
git merge --no-ff develop -m "chore: release sprint N"
git tag -a v0.N.0 -m "Fin du sprint N"
git push origin main --tags
```

Tags prévus : `v0.0.0` (sprint 0), `v0.1.0` (sprint 1), `v0.2.0` (sprint 2), **`v1.0.0` (gel du 2 décembre)**.

> Même seul, on passe par des Pull Requests : l'historique GitHub devient une preuve du processus de développement, réutilisable dans le livre (partie *Méthodes*).

---

## Priorisation (MoSCoW), adaptée à un seul développeur

| Priorité        | Contenu                                                                                                                                                                                                                                                                                                                   |
| ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Must**   | **Authentification JWT avec rôles (`client`, `agent`, `admin`)**, FAQ JSON + Rasa, machine à états, bus d'événements, persistance, escalade, espace client, espace agent, WebSocket authentifié, **journal des conversations consultable**, seed ≥ 10/table, README, captures, livre ≥ 20 pages |
| **Should** | Suivi de commande (form Rasa), statistiques admin, timeout de session, tests Pytest + `rasa test`, Docker Compose                                                                                                                                                                                                       |
| **Could**  | Éditeur FAQ admin, satisfaction client, tests Vitest, tracker store SQL Rasa, notifications toast                                                                                                                                                                                                                        |
| **Won't**  | OAuth/SSO, refresh tokens, réinitialisation du mot de passe, vérification par email, déploiement cloud, multilingue, canaux externes (WhatsApp, Messenger)                                                                                                                                                             |

> **Pourquoi l'authentification en premier ?** Le rôle de l'utilisateur connecté conditionne toute l'application : les routes accessibles côté frontend, les autorisations des routes backend, les salles WebSocket rejointes, l'affectation des escalades aux agents (RM2), l'unicité de la conversation active d'un client (RM4) et l'auteur de chaque événement du journal. La construire d'abord évite de reprendre toutes les routes et pages ensuite.

En cas de retard, on sacrifie d'abord les « Could », puis les « Should ». **Jamais les « Must ».**

**Règles pour tenir les délais seul :**

- Rédiger le livre **chaque soir** (30–60 min) à partir de ce qui a été fait dans la journée, plutôt que tout à la fin.
- Faire une capture d'écran dès qu'une fonctionnalité marche, directement dans `captures/`.
- Utiliser les composants shadcn tels quels, sans personnalisation visuelle avant le sprint 3.
- Si une tâche dépasse de plus de 50 % son temps estimé, la simplifier ou la repousser.

---

## Sprint 0 – Fondations et conception

**Jeudi 26 novembre** (1 jour) · Étapes 1 et 2 · Tag `v0.0.0`

| #   | Tâche                                                                             | Branche                     | Durée | Fait |
| --- | ---------------------------------------------------------------------------------- | --------------------------- | ------ | ---- |
| 0.1 | Dépôt Git/GitHub, `main` + `develop`, `.gitignore`, protection de `main` | — (sur `main`)           | 0,5 h  | ☑   |
| 0.2 | Projet `rasa/` (uv, Python 3.10, `rasa init`), vérifier `rasa train`        | `chore/init-rasa`         | 1,5 h  | ☑   |
| 0.3 | Projet `backend/` (uv, Python 3.12, FastAPI `/health`)                         | `chore/init-backend`      | 0,5 h  | ☑   |
| 0.4 | Projet `frontend/` (Vite, Tailwind, shadcn, dépendances)                        | `chore/init-frontend`     | 1 h    | ☑   |
| 0.5 | Domaine métier fictif + règles RM1–RM5                                          | `docs/conception`         | 0,5 h  | ☑   |
| 0.6 | Diagrammes : cas d'utilisation, classes, états, architecture                      | `docs/conception`         | 2 h    | ☑   |
| 0.7 | Catalogue des intentions et des événements                                       | `docs/conception`         | 0,5 h  | ☑   |
| 0.8 | Squelette du livre IMRED + Introduction (soir)                                     | `docs/livre-introduction` | 1 h    | ☑   |

**Définition de terminé :** les 3 services démarrent localement, les diagrammes sont dans `docs/conception/`, l'introduction est rédigée, `v0.0.0` est taggé sur `main`.

---

## Sprint 1 – Authentification et cerveau du chatbot

**Vendredi 27 → samedi 28 novembre** (2 jours) · Étapes 3, 4, 6, début de la 7 (auth) et de la 9 (socle frontend) · Tag `v0.1.0`

| #                                                   | Tâche                                                                                                                                                                   | Branche                 | Durée | Fait |
| --------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------- | ------ | ---- |
| **Vendredi 27 – Authentification et rôles** |                                                                                                                                                                          |                         |        |      |
| 1.1                                                 | Config BDD (`database.py`, `config.py`), modèle `User` (rôle `client`/`agent`/`admin`, `is_available`), migration Alembic initiale                       | `feat/auth-backend`   | 1 h    | ☑   |
| 1.2                                                 | Hash des mots de passe (`pwdlib` + argon2), JWT (PyJWT, `sub` + `role`, 8 h), `POST /auth/register` (clients uniquement), `POST /auth/login`, `GET /auth/me` | `feat/auth-backend`   | 1,5 h  | ☑   |
| 1.3                                                 | Dépendances `get_current_user` et `require_role(...)` + tests Pytest (inscription, connexion, accès refusé selon le rôle)                                        | `feat/auth-backend`   | 1 h    | ☑   |
| 1.4                                                 | Seed des comptes de démo (≥ 10 utilisateurs : clients, agents, 1 admin)                                                                                                | `feat/auth-backend`   | 0,5 h  | ☑   |
| 1.5                                                 | Frontend : routing, client Axios + intercepteur (token, 401 → déconnexion), `authStore` Zustand persistant                                                           | `feat/auth-frontend`  | 1,5 h  | ☑   |
| 1.6                                                 | Pages connexion et inscription (React Hook Form + Zod), `<ProtectedRoute roles={...}>`, redirection selon le rôle, layout par rôle (client / agent / admin)          | `feat/auth-frontend`  | 1,5 h  | ☑   |
| —                                                  | Livre (soir) : Méthodes, sécurité, rôles et autorisations                                                                                                            | `docs/livre-methodes` | 0,5 h  | ☑   |
| **Samedi 28 – Rasa**                         |                                                                                                                                                                          |                         |        |      |
| 1.7                                                 | `knowledge_base/faq.json` : ≥ 20 entrées sur 5–6 thèmes                                                                                                            | `feat/knowledge-base` | 1,5 h  | ☑   |
| 1.8                                                 | `nlu.yml` : intentions, entités (regex `order_id`, `email`), lookup                                                                                               | `feat/rasa-nlu`       | 2 h    | ☑   |
| 1.9                                                 | `domain.yml`, `config.yml` (DIET + FallbackClassifier), `endpoints.yml`                                                                                            | `feat/rasa-nlu`       | 1 h    | ☑   |
| 1.10                                                | Rules, stories, form `order_status_form`                                                                                                                               | `feat/rasa-dialogues` | 1,5 h  | ☑   |
| 1.11                                                | Actions : `action_answer_faq`, `action_handle_fallback`, `action_escalate`, `action_session_start`                                                               | `feat/rasa-actions`   | 2 h    | ☑   |
| —                                                  | Livre (soir) : Méthodes, partie Rasa et NLU                                                                                                                             | `docs/livre-methodes` | 0,5 h  | ☑   |

**Définition de terminé :** un client peut s'inscrire et se connecter ; chaque rôle arrive sur son espace et ne peut pas accéder aux autres ; en `rasa shell`, FAQ, fallback et escalade fonctionnent ; `v0.1.0` est taggé.

---

## Sprint 2 – Intégration de bout en bout et temps réel

**Dimanche 29 → lundi 30 novembre** (2 jours) · Étapes 7 à 10 · Tag `v0.2.0`

| #                                                    | Tâche                                                                                                                                         | Branche                   | Durée | Fait |
| ---------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------- | ------ | ---- |
| **Dimanche 29 – Cœur événementiel et API** |                                                                                                                                                |                           |        |      |
| 2.1                                                  | `events/bus.py` + tests unitaires                                                                                                            | `feat/event-bus`        | 1,5 h  | ☑   |
| 2.2                                                  | `domain/state_machine.py` + tests unitaires                                                                                                  | `feat/state-machine`    | 1,5 h  | ☑   |
| 2.3                                                  | Modèles restants (`Order`, `Conversation`, `Message`, `Escalation`, `ConversationEvent`) + migration                                | `feat/backend-models`   | 1 h    | ☑   |
| 2.4                                                  | Schémas Pydantic, services, routes REST protégées par rôle (conversations, messages, escalations, orders)                                  | `feat/backend-api`      | 2 h    | ☑   |
| 2.5                                                  | `rasa_client` + pipeline d'un message (`message_service`)                                                                                  | `feat/message-pipeline` | 2 h    | ☑   |
| 2.6                                                  | `scripts/seed.py` complété (≥ 10 enregistrements par table) + `db/schema.sql`                                                           | `feat/seed-data`        | 1 h    | ☑   |
| —                                                   | Livre (soir) : Résultats, partie backend (extraits du bus et de la machine à états)                                                         | `docs/livre-resultats`  | 0,5 h  | ☑   |
| **Lundi 30 – Temps réel et interfaces**      |                                                                                                                                                |                           |        |      |
| 2.7                                                  | Abonnés du bus : journal (`conversation_events`, avec l'auteur de l'événement), machine à états, affectation d'agent                    | `feat/event-handlers`   | 1,5 h  | ☑   |
| 2.8                                                  | WebSocket authentifié (`/ws?token=...`) : `ConnectionManager`, salles par conversation et par rôle, abonné WebSocket au bus             | `feat/websocket`        | 2 h    | ☑   |
| 2.9                                                  | Espace client : composants de chat (ChatWindow, MessageBubble, QuickReplies), bandeau d'état, branchement API + WebSocket (`use-websocket`) | `feat/client-space`     | 2,5 h  | ☑   |
| 2.10                                                 | Espace agent : file des escalades, prise en charge, réponse, clôture, disponibilité                                                         | `feat/agent-space`      | 2,5 h  | ☑   |
| 2.11                                                 | **Test d'intégration manuel** : client → bot → escalade → agent → clôture (2 navigateurs, 2 comptes)                               | `fix/*` si besoin       | 1 h    | ☑   |
| —                                                   | Captures d'écran des fonctionnalités terminées                                                                                              | `docs/captures`         | 0,5 h  | ☑   |

**Définition de terminé :** le scénario complet fonctionne dans deux navigateurs connectés avec deux rôles différents, sans rechargement ; le journal se remplit en base ; `v0.2.0` est taggé.

> Le sprint 2 est le plus chargé (≈ 9,5 h par jour). Si le dimanche déborde, la tâche 2.6 (seed complet) glisse au mardi matin : elle n'est pas nécessaire au test d'intégration, qui peut se faire avec quelques données créées à la main.

> **Point de contrôle (lundi 30 au soir) :** si le scénario complet ne fonctionne pas, on n'ajoute plus aucune fonctionnalité : le sprint 3 commence par des branches `fix/*` jusqu'à ce que le scénario passe.

---

## Sprint 3 – Admin, tests, documentation et gel

**Mardi 01 → mercredi 02 décembre** (2 jours) · Étapes 9 (admin), 11, 12 et 13 · Tag **`v1.0.0`**

| #                     | Tâche                                                                                                                                                                                                            | Branche                    | Durée | Fait |
| --------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------- | ------ | ---- |
| **Mardi 01**    |                                                                                                                                                                                                                   |                            |        |      |
| 3.1                   | Admin : **journal des conversations** (liste + chronologie des événements)                                                                                                                                | `feat/admin-log`         | 2 h    | ☑   |
| 3.2                   | Admin : statistiques (conversations, taux d'escalade, intentions fréquentes)                                                                                                                                     | `feat/admin-stats`       | 1,5 h  | ☑   |
| 3.2b                  | Admin : **gestion des utilisateurs** (liste, création d'agents et d'admins, désactivation / réactivation)                                                                                                | `feat/admin-users`       | 1,5 h  | ☑   |
| 3.3                   | Timeout de session (`session_watcher`)                                                                                                                                                                          | `feat/session-timeout`   | 1 h    | ☑   |
| 3.3b                  | Action `action_order_status` + validation du form via `GET /api/orders/{id}`                                                                                                                                  | `feat/rasa-order-status` | 1 h    | ☑   |
| 3.3c                  | Espace client : **« Mes commandes »** (liste et bouton « Suivre »)                                                                                                                                      | `feat/client-orders`     | 1 h    | ☑   |
| 3.3d                  | Espace client : **historique des conversations** (conversation en cours incluse, anciennes en lecture seule)                                                                                                | `feat/client-history`    | 1,5 h  | ☑   |
| 3.4                   | Tests Pytest : API, pipeline, escalade, WebSocket                                                                                                                                                                 | `test/backend`           | 2 h    | ☑   |
| 3.5                   | `rasa test` (NLU + core) + matrice de confusion pour le livre                                                                                                                                                   | `test/rasa`              | 1 h    | ☑   |
| —                    | Livre (soir) : Résultats (captures commentées, tests, mesures)                                                                                                                                                  | `docs/livre-resultats`   | 1 h    | ☑   |
| **Mercredi 02** |                                                                                                                                                                                                                   |                            |        |      |
| 3.6                   | Dockerfiles + `docker-compose.yml`, test d'un `docker compose up` à froid                                                                                                                                    | `chore/docker`           | 1,5 h  | ☑   |
| 3.7                   | README complet (avec et sans Docker, comptes de démo) + `requirements.txt` via `uv export` ; remplacer `frontend/README.md` (modèle Vite) et retirer les fichiers inutilisés de `frontend/src/assets/` | `docs/readme`            | 1 h    | ☑   |
| 3.8                   | Captures finales dans `captures/`                                                                                                                                                                               | `docs/captures`          | 0,5 h  | ☑   |
| 3.9                   | Livre : Évaluation, Conclusion, annexes, section « Environnement de test »                                                                                                                                     | `docs/livre-final`       | 2 h    | ☑   |
| 3.10                  | Relecture du livre (faire relire par le binôme si possible), vérifier ≥ 20 pages A4, export PDF                                                                                                                | `docs/livre-final`       | 1 h    | ☐   |
| 3.11                  | Scénario de démo écrit et chronométré, `make reset-demo`                                                                                                                                                   | `chore/demo`             | 0,5 h  | ☐   |
| 3.12                  | **Gel à 20h00** : versions alignées en `1.0.0` (API FastAPI, `pyproject.toml` backend et rasa, `package.json`), fusion `develop` → `main`, tag `v1.0.0`                                      | —                         | 0,5 h  | ☐   |

**Définition de terminé :** toutes les cases « Must » et « Should » sont cochées, les tests passent, le livre est en PDF, `v1.0.0` est taggé sur `main`.

---

## Jeudi 03 décembre – Livraison (hors sprint, pas de nouveau code)

Seules des branches `hotfix/*` sont autorisées, et uniquement pour un bug bloquant la démo.

- ☐ Impression et **reliure** du livre (prévoir la boutique tôt dans la journée).
- ☐ Préparer les dossiers `-code` et `-livre` depuis le tag `v1.0.0` (sans `node_modules/` ni `.venv/`).
- ☐ Compresser avec **WinRAR** : `Groupe 8-M1 EN Chatbot d'assistance client événementiel.rar`.
- ☐ Décompresser sur une machine propre et suivre le README de bout en bout.
- ☐ Répétition complète de la démonstration.
- ☐ Copie de l'archive sur une clé USB + une copie sur le cloud.

## Vendredi 04 décembre – Dépôt

- ☐ Présence des **deux membres du groupe** au Bureau Anktaso entre **12h00 et 16h00.**
- ☐ Livre relié + archive `.rar` + machine prête pour la démo.

---

## Suivi quotidien

Pas de journal de bord séparé : le suivi se lit dans les cases ☐ → ☑ de ce fichier, mises à jour à chaque tâche terminée, et dans l'historique GitHub (une branche et une Pull Request par tâche, commits datés). C'est cette trace qui sert à la partie *Évaluation* du livre (ce qui a été fait chaque jour, retards, corrections).

# Tests automatisés du backend (tâche 3.4)

**Date :** 28 novembre 2026 (chiffres mis à jour après les corrections de la revue de cohérence)

## Résultats

| Suite | Tests | Résultat |
|---|---|---|
| Backend (Pytest) | 305 | tous passent (≈ 30 s) |
| Actions Rasa et composant `UnknownWordsFallback` (Pytest) | 55 | tous passent |
| Frontend (Vitest) | 69 | tous passent |

**Couverture du backend** (lignes et branches de `backend/app/`) : **98 %**.

## Ce qui est couvert

| Domaine de l'étape 11 | Fichiers de `backend/tests/` |
|---|---|
| Machine à états, bus d'événements | `test_state_machine.py`, `test_event_bus.py`, `test_event_handlers.py` |
| Authentification et rôles | `test_auth.py`, `test_orders_token.py` |
| API REST | `test_conversations_api.py`, `test_orders_api.py`, `test_admin_*.py`, `test_conversation_history.py` |
| Pipeline d'un message (Rasa simulé) | `test_message_pipeline.py`, `test_rasa_client.py` |
| Escalade et affectation (RM1, RM2) | `test_escalations.py`, `test_event_handlers.py` |
| Expiration de session (RM3) | `test_session_watcher.py` |
| WebSocket | `test_websocket.py` |
| Scénario complet et cas rares | `test_end_to_end.py`, `test_edge_cases.py` |

Rasa est simulé et la base est en mémoire : les tests ne touchent ni la base de démo ni les serveurs lancés.

Non couvert : surtout les représentations `__repr__` des modèles, l'ouverture de la vraie base et le journal d'erreur de la tâche de fond.

## Relancer

Depuis `backend/` :

```bash
uv run pytest --cov=app --cov-branch --cov-report=term-missing
```

Depuis `rasa/` :

```bash
uv run pytest
```

Depuis `frontend/` :

```bash
npx vitest run
```

# Test d'intégration manuel – sprint 2 (tâche 2.11)

**Date :** samedi 28 novembre 2026 · **Version :** `develop` après la PR #24 · **Résultat : réussi**, après une correction (FAQ).

## Environnement

| Service | Lancement | Port |
|---|---|---|
| Rasa (modèle `20261127-141112-independent-zinfandel`) | `uv run rasa run --enable-api --cors "*"` | 5005 |
| Serveur d'actions | `uv run rasa run actions` | 5055 |
| Backend FastAPI | `uv run uvicorn app.main:app` | 8000 |
| Frontend Vite | `npm run dev` | 5173 |

Données : base de démo (`python -m scripts.seed`). Deux sessions ouvertes en même temps, dans deux onglets, sans rechargement :

- **Cliente :** Nirina Rabe (`nirina.rabe@exemple.mg`), connectée par le formulaire.
- **Conseillère :** Fanja Rakotomalala (`fanja@tsenako.mg`), disponible.

Tiana est mise indisponible pour que l'affectation automatique (RM2) soit prévisible.

## Scénario et résultats

| # | Action | Attendu | Résultat |
|---|---|---|---|
| 1 | La cliente ouvre `/client` | Accueil de Rasa avec 6 thèmes en boutons | ✅ |
| 2 | Bouton « Paiement » | Liste des questions du thème en boutons | ✅ |
| 3 | Bouton « Comment payer par Mobile Money ? » | Réponse FAQ correspondante | ❌ puis ✅ après correction (voir défaut 1) |
| 4 | « Je veux parler à un conseiller s'il vous plaît » | Escalade (RM1), affectation automatique (RM2) | ✅ Bandeau client « Fanja Rakotomalala », ligne « Fanja a rejoint la conversation » |
| 5 | Côté agent | Notification « Une conversation vous a été affectée », conversation dans « Mes conversations » | ✅ |
| 6 | La conseillère répond | Message reçu en direct par la cliente | ✅ |
| 7 | La cliente répond | Message reçu en direct par la conseillère | ✅ |
| 8 | La conseillère clôture (confirmation) | Côté client : « Demande traitée · Clôturée par Fanja » et notation | ✅ |
| 9 | La cliente note 5/5 | Conversation fermée, « Nouvelle conversation » proposée | ✅ |

**Journal (RM5) de la conversation 17 :** 24 lignes, dans l'ordre et avec leur auteur. Les transitions sont `NOUVELLE → EN_COURS_BOT → EN_ATTENTE_AGENT → EN_COURS_AGENT → RESOLUE → FERMEE`. La conversation finit avec `satisfaction = 5` et `ended_at` renseigné. Aucune erreur dans la console des deux onglets.

**RM2 vérifiée en conditions réelles.** Un autre client a demandé un conseiller dans la même seconde, et une escalade attendait déjà dans la file. Les trois affectations respectent la règle « l'agent le moins chargé, puis la plus ancienne affectation ».

## Défauts trouvés

1. **Corrigé : bouton de question FAQ mal servi.** Le bouton renvoie la question de référence (« Comment payer par Mobile Money ? »). Mais l'entrée « moyens de paiement », qui a les mots-clés « mobile money », obtenait un meilleur score que l'entrée dont c'était exactement la question.
   - Correction (`rasa/actions/faq.py`) : une question posée mot pour mot désigne directement son entrée.
   - Test ajouté : chaque question de la FAQ renvoie sa propre entrée.
2. **Reporté à la tâche 3.5 : NLU trop sûr de lui sur du texte sans sens.** « azerty » est classé `affirm` (0,95), « hmm » `greet` (0,81). Le parcours RM1 « deux incompréhensions » se déclenche donc rarement avec ce type de saisie. À traiter avec `rasa test` : exemples négatifs, ajustement du seuil.
   - Traité à la tâche 3.5 : composant `UnknownWordsFallback` (voir [test-rasa.md](test-rasa.md)).
3. **Limite du protocole.** La session est stockée dans le `localStorage`, partagé par les onglets d'un même navigateur. Pour la démo à deux rôles, utiliser deux navigateurs, ou une fenêtre privée, plutôt que deux onglets.

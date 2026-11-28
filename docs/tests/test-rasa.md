# Évaluation du modèle Rasa (tâche 3.5)

**Date :** 28 novembre 2026 · Rasa 3.6 · pipeline de `rasa/config.yml` (DIETClassifier, 100 époques)

## Dialogues (`rasa test core`)

| Mesure | Résultat |
|---|---|
| Stories de `rasa/tests/test_stories.yml` | 14 / 14 correctes |
| Actions prédites | 54 / 54 correctes |

Ce test fournit les intentions attendues : il évalue l'enchaînement des actions, pas la compréhension des phrases.

## Compréhension (validation croisée en 5 plis)

| Mesure (sur les plis de test) | Avant | Après ajout d'exemples |
|---|---|---|
| Exemples d'intentions | 206 | 323 |
| Intentions : exactitude | 0,675 | **0,799** |
| Intentions : F1 | 0,648 | **0,798** |
| Entités : F1 | 0,87 | **0,89** |

Sur les données d'entraînement, les scores sont de 1,00 : seuls les plis de test mesurent la généralisation. Les exemples ajoutés se ressemblent en partie, le score « après » est donc probablement un peu optimiste par rapport à des messages de vrais clients.

### F1 par intention (après)

| Intention | F1 | Intention | F1 |
|---|---|---|---|
| thank | 0,88 | ask_faq | 0,80 |
| request_human | 0,87 | goodbye | 0,78 |
| greet | 0,86 | affirm | 0,76 |
| inform | 0,85 | deny | 0,75 |
| ask_order_status | 0,83 | complain | 0,74 |
| | | out_of_scope | 0,74 |

La première mesure montrait surtout que les réclamations (`complain`) étaient mal reconnues (F1 0,17, rappel 0,13), alors qu'elles déclenchent l'escalade (RM1). Leur rappel est passé à 0,74.

Confusions restantes les plus fréquentes : questions de la FAQ prises pour des réclamations (5 cas), réclamations prises pour des questions de la FAQ (4 cas).

## Matrices de confusion

| Fichier | Contenu |
|---|---|
| `rasa/matrice-intentions-avant.png` | Intentions, avant l'ajout d'exemples |
| `rasa/matrice-intentions.png` | Intentions, après |
| `rasa/matrice-entites.png` | Entités (après) |
| `rasa/matrice-dialogues.png` | Actions des stories de test |
| `rasa/rapport-intentions.json` | Précision, rappel et F1 détaillés (après) |

## Limite connue : le charabia n'est pas détecté

Des messages sans aucun sens sont souvent reconnus avec assurance : `xqzt brrr` → `affirm` (0,79), `qsdfghjk` → `affirm` (0,91). Le seuil de `FallbackClassifier` (0,4) n'est alors pas franchi, et l'assistant ne demande pas de reformuler. Le modèle précédent avait le même défaut. Les deux incompréhensions de RM1 se produisent donc rarement avec de vrais messages.

## Relancer

Depuis `rasa/` :

```bash
uv run rasa test core --stories tests/test_stories.yml
```

```bash
uv run rasa test nlu --nlu data --cross-validation --folds 5
```

Les résultats sont écrits dans `rasa/results/` (non versionné).

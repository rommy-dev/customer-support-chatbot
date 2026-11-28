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

## Correction : détection du charabia

La première évaluation montrait que des messages sans aucun sens étaient reconnus avec assurance (`qsdfghjk` → `affirm` à 0,91). Le seuil de `FallbackClassifier` n'était pas franchi, et les deux incompréhensions de RM1 ne se produisaient presque jamais.

Le composant `rasa/components/unknown_words.py`, placé après `FallbackClassifier`, classe en `nlu_fallback` un message dont **aucun** mot significatif ne figure dans le vocabulaire d'entraînement, même à une faute de frappe près.

| Vérification | Résultat |
|---|---|
| 5 charabias (`xqzt brrr`, `qsdfghjk`…) | tous classés `nlu_fallback` |
| 120 questions de la FAQ | aucune rejetée |
| Fautes de frappe (`livrason`, `remboursemnt`) | reconnues |
| Deux charabias de suite | reformulation, puis escalade (RM1) |

### Le prix de cette règle

| Validation croisée, intentions | Sans le composant | Avec le composant |
|---|---|---|
| Exactitude | 0,799 | 0,744 |
| Précision | 0,824 | **0,877** |
| F1 | 0,798 | 0,787 |

L'assistant se trompe moins souvent d'intention, mais répond plus souvent « reformulez » : un message fait uniquement de mots jamais vus est refusé, même s'il a un sens. En validation croisée, cela touche surtout les salutations et remerciements d'un seul mot, retirés du vocabulaire avec leur pli (rappel de `thank` : 0,54) ; le modèle livré, entraîné sur tous les exemples, les connaît. Pour un client, un mot inconnu isolé donne donc une demande de reformulation, puis un conseiller.

Les chiffres des sections précédentes (« Après ajout d'exemples », F1 par intention) ont été mesurés **sans** le composant. La matrice des intentions, celle des entités et `rapport-intentions.json` correspondent au modèle livré, **avec** le composant.

## Relancer

Depuis `rasa/` :

```bash
uv run rasa test core --stories tests/test_stories.yml
```

```bash
uv run rasa test nlu --nlu data --cross-validation --folds 5
```

Les résultats sont écrits dans `rasa/results/` (non versionné).

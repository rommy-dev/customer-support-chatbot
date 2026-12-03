# Domaine métier et règles de gestion

**Projet 8 – Chatbot d'assistance client événementiel**

## 1. Contexte fictif

**Tsenako** (« mon marché » en malgache) est une boutique en ligne **fictive** basée à Antananarivo. Elle vend des produits du quotidien (petit électroménager, accessoires high-tech, maison) et livre à Antananarivo et en province.

Son service client reçoit chaque jour les mêmes questions : délais de livraison, suivi d'une commande, retours, moyens de paiement, horaires. Le chatbot traite ces demandes répétitives à partir d'une **base de connaissances JSON** et transmet à un **agent humain** les cas qu'il ne sait pas traiter.

> Toutes les données (entreprise, clients, commandes, montants) sont fictives et générées par le script de seed.

## 2. Périmètre du service client

| Thème | Exemples de demandes | Traité par |
|---|---|---|
| Livraison | délais, zones desservies, frais | FAQ JSON |
| Commandes | suivi d'une commande `CMD-xxxxx` | Formulaire Rasa + API backend |
| | modification, annulation | FAQ JSON, puis conseiller |
| Retours et remboursements | conditions, délai de retour, remboursement | FAQ JSON |
| Paiement | Mobile Money, carte bancaire, paiement à la livraison | FAQ JSON |
| Compte client | création, connexion, mot de passe oublié | FAQ JSON |
| Horaires et contact | horaires du service client, adresse, téléphone | FAQ JSON |
| Réclamation, cas non couvert | colis endommagé, litige, demande incomprise | **Escalade vers un agent** |

**Hors périmètre :** prise de commande par le chatbot, paiement en ligne, canaux externes (WhatsApp, Messenger).

**Prise de commande hors application :** dans la fiction, la boutique prend les commandes et les paiements par un canal qui n'est pas développé ici. L'application n'a ni panier ni paiement : le catalogue de la landing est une vitrine, et les commandes `CMD-…` viennent des données de démo. La FAQ décrit ce processus sans désigner d'écran du site.

**Back-office hors application :** modifier ou annuler une commande, modifier ou fermer un compte, réinitialiser un mot de passe. Ni le bot ni l'espace agent ne le font : le conseiller recueille la demande dans la conversation et la transmet à l'équipe concernée de la boutique fictive, qui la traite hors de l'application. La FAQ le dit au client.

## 3. Acteurs

| Acteur | Rôle applicatif | Responsabilités |
|---|---|---|
| Client | `client` | S'inscrit, discute avec le bot, suit une commande, demande un humain, évalue la conversation |
| Chatbot | — (système) | Comprend l'intention (NLU), répond via la FAQ, exécute les actions, déclenche l'escalade |
| Agent | `agent` | Se déclare disponible, reçoit les escalades, prend en charge, répond, clôture |
| Administrateur | `admin` | Consulte le journal des conversations et les statistiques, gère les comptes et la disponibilité des agents |

## 4. Objets métier

| Objet | Description | Valeurs clés |
|---|---|---|
| Commande (`Order`) | Achat d'un client, identifiant `CMD-` suivi de 5 chiffres | `en_preparation`, `expediee`, `livree`, `annulee` |
| Conversation | Échange entre un client et le service client (bot puis éventuellement agent) | États de la machine à états (voir `etats-conversation.md`) |
| Message | Un énoncé dans une conversation | Émetteur : `client`, `bot`, `agent`, `system` |
| Escalade | Transfert d'une conversation vers un agent humain | `en_attente`, `affectee`, `resolue` |
| Événement de conversation | Ligne du journal : ce qui s'est passé, quand et par qui | Type `domaine.action` (ex. `conversation.escalated`) |

## 5. Glossaire

- **Intention** : ce que le client veut faire, déduit de son message par Rasa (ex. `ask_order_status`).
- **Confiance** : score de 0 à 1 associé à l'intention prédite.
- **Fallback** : réponse du bot quand la confiance est trop faible (« Pouvez-vous reformuler ? »).
- **Session** : période pendant laquelle un client a une conversation active.
- **Conversation active** : conversation dont l'état n'est ni `RESOLUE`, ni `FERMEE`, ni `ABANDONNEE`.
- **Journal** : table `conversation_events`, historique de tous les événements d'une conversation.

## 6. Règles de gestion

### RM1 – Escalade vers un agent humain

Une conversation passe à l'état `EN_ATTENTE_AGENT` dans l'un des trois cas suivants :
1. la confiance NLU est **inférieure à 0,4 deux fois de suite** (la première fois, le bot demande de reformuler) ;
2. le client **demande explicitement** un humain (intention `request_human`) ;
3. le client **exprime une réclamation** (intention `complain`).

Le compteur d'incompréhensions est remis à zéro dès qu'un message est compris.

### RM2 – Affectation d'un agent

Une escalade est affectée automatiquement à l'**agent disponible** (`is_available = true`) ayant **le moins de conversations actives**. En cas d'égalité, on choisit l'agent dont la dernière affectation est la plus ancienne.

Si aucun agent n'est disponible, l'escalade reste `en_attente` dans la file. Elle est affectée dès qu'un agent se déclare disponible, ou quand un agent la prend en charge manuellement.

### RM3 – Expiration de session

Une conversation **sans nouveau message depuis 15 minutes** passe à l'état `ABANDONNEE`. Cette règle s'applique aux états où seul l'assistant répond (`NOUVELLE`, `EN_COURS_BOT`, `CLARIFICATION`). Elle ne s'applique ni à `EN_ATTENTE_AGENT`, où la demande reste dans la file jusqu'à sa prise en charge (RM2), même si le client n'écrit plus, ni à `EN_COURS_AGENT`, où un conseiller s'occupe du client. Une tâche de fond vérifie l'inactivité toutes les 60 secondes. Le délai est réglable par `SESSION_TIMEOUT_MINUTES`.

### RM4 – Une seule conversation active par client

Un client ne peut avoir **qu'une seule conversation active** à la fois. S'il se reconnecte, il retrouve sa conversation en cours avec son historique. Il ne peut en ouvrir une nouvelle qu'après la clôture (`RESOLUE`, `FERMEE`) ou l'abandon (`ABANDONNEE`) de la précédente.

### RM5 – Traçabilité des transitions

**Chaque transition d'état** produit une ligne dans le journal `conversation_events`. Cette ligne contient le type d'événement, l'état de départ, l'état d'arrivée, l'**auteur** (client, agent, admin ou `system` pour le bot et les tâches de fond) et la date. Une transition non autorisée par la machine à états est refusée et n'est pas journalisée.

## 7. Traçabilité des règles

| Règle | Événement déclencheur | Composant qui l'applique | Vérification |
|---|---|---|---|
| RM1 | `nlu.low_confidence`, intention `request_human` / `complain` | Machine à états + action Rasa `action_handle_fallback` / `action_escalate` | Tests de la machine à états, `rasa test` |
| RM2 | `conversation.escalated` | `escalation_service` (abonné au bus) | Test Pytest d'affectation |
| RM3 | `session.timeout` | `session_watcher` (tâche de fond) | Test Pytest avec horloge simulée |
| RM4 | `session.started` | `conversation_service` | Test API : 2e ouverture → conversation existante renvoyée |
| RM5 | `conversation.state_changed` | Abonné « journal » du bus | Test : une transition = une ligne en base |

# Diagramme de cas d'utilisation

**Projet 8 – Chatbot d'assistance client événementiel**

Mermaid n'a pas de type « cas d'utilisation » natif : on utilise un `flowchart` où les acteurs sont à l'extérieur du cadre du système et les cas d'utilisation sont des ovales à l'intérieur. Les flèches pointillées représentent les relations `<<include>>` et `<<extend>>`.

```mermaid
flowchart LR
    client["👤 Client"]
    agent["🎧 Agent"]
    admin["🛠️ Administrateur"]
    bot["🤖 Chatbot (Rasa)"]

    subgraph systeme["Système d'assistance client Tsenako"]
        direction TB
        uc_register(["S'inscrire"])
        uc_login(["Se connecter"])
        uc_profile(["Consulter son profil"])
        uc_chat(["Discuter avec le chatbot"])
        uc_faq(["Obtenir une réponse de la FAQ"])
        uc_order(["Suivre une commande"])
        uc_orders(["Consulter ses commandes"])
        uc_human(["Demander un agent humain"])
        uc_resume(["Reprendre sa conversation"])
        uc_history(["Relire ses anciennes conversations"])
        uc_rate(["Évaluer la conversation"])

        uc_escalate(["Escalader la conversation"])

        uc_avail(["Changer sa disponibilité"])
        uc_queue(["Consulter la file des escalades"])
        uc_take(["Prendre en charge une escalade"])
        uc_reply(["Répondre au client"])
        uc_close(["Clôturer la conversation"])

        uc_log(["Consulter le journal des conversations"])
        uc_stats(["Consulter les statistiques"])
        uc_users(["Gérer les agents"])
        uc_kb(["Gérer la base FAQ (non réalisé)"])
    end

    client --- uc_register
    client --- uc_login
    client --- uc_profile
    client --- uc_chat
    client --- uc_order
    client --- uc_orders
    client --- uc_human
    client --- uc_resume
    client --- uc_history
    client --- uc_rate

    agent --- uc_login
    agent --- uc_profile
    agent --- uc_avail
    agent --- uc_queue
    agent --- uc_take
    agent --- uc_reply
    agent --- uc_close

    admin --- uc_login
    admin --- uc_profile
    admin --- uc_log
    admin --- uc_stats
    admin --- uc_users
    admin --- uc_kb

    uc_faq --- bot
    uc_escalate --- bot

    uc_chat -. "&lt;&lt;include&gt;&gt;" .-> uc_faq
    uc_order -. "&lt;&lt;extend&gt;&gt;" .-> uc_chat
    uc_human -. "&lt;&lt;include&gt;&gt;" .-> uc_escalate
    uc_chat -. "&lt;&lt;extend&gt;&gt; (RM1 : 2 incompréhensions)" .-> uc_escalate
    uc_take -. "&lt;&lt;include&gt;&gt;" .-> uc_queue
```

## Description des cas d'utilisation

| Cas d'utilisation | Acteur | Règle | Priorité |
|---|---|---|---|
| Consulter son profil | Tous | Lecture seule | Could |
| S'inscrire | Client | Inscription réservée au rôle `client` | Must |
| Se connecter | Tous | JWT 8 h, redirection vers l'espace du rôle | Must |
| Discuter avec le chatbot | Client | RM4 : une seule conversation active | Must |
| Obtenir une réponse de la FAQ | Chatbot | Lecture de `knowledge_base/faq.json` | Must |
| Suivre une commande | Client | Formulaire Rasa, vérification via l'API | Should |
| Consulter ses commandes | Client | « Mes commandes » : lecture seule, bouton « Suivre » (`GET /api/orders`) | Should |
| Demander un agent humain | Client | RM1 (demande explicite) | Must |
| Escalader la conversation | Chatbot | RM1 (2 incompréhensions, réclamation), RM2 (affectation) | Must |
| Reprendre sa conversation | Client | RM4 (reconnexion), RM3 (expiration à 15 min) | Must |
| Relire ses anciennes conversations | Client | Historique dans le menu, lecture seule (RM4 : une seule conversation active) | Should |
| Évaluer la conversation | Client | Note de satisfaction de 1 à 5 en fin de conversation | Could |
| Changer sa disponibilité | Agent | `is_available`, utilisé par RM2 | Must |
| Consulter la file des escalades | Agent | Mise à jour en temps réel (WebSocket) | Must |
| Prendre en charge une escalade | Agent | Affectation manuelle si RM2 n'a trouvé personne | Must |
| Répondre au client | Agent | Messages en temps réel | Must |
| Clôturer la conversation | Agent (admin aussi) | Transition `EN_COURS_AGENT → RESOLUE` ; l'admin peut aussi clôturer depuis le journal une conversation avec l'assistant ou un conseiller | Must |
| Consulter le journal des conversations | Admin | RM5 : chronologie des événements | Must |
| Consulter les statistiques | Admin | Taux d'escalade, intentions fréquentes | Should |
| Gérer les agents | Admin | Liste des comptes, création des `agent` / `admin`, désactivation et réactivation (jamais de suppression), disponibilité des conseillers. Désactivation refusée : son propre compte, un conseiller avec des conversations en cours, un client en attente d'un conseiller ou en échange avec lui | Must |
| Gérer la base FAQ | Admin | **Non réalisé.** La FAQ se modifie directement dans `knowledge_base/faq.json` (validé par `faq.schema.json`), puis on redémarre le serveur d'actions, qui garde le fichier en cache | Could |

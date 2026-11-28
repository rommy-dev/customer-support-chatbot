# Diagramme d'états-transitions de la conversation

**Projet 8 – Chatbot d'assistance client événementiel**

C'est le diagramme central du projet : chaque conversation est une **machine à états** pilotée par les **événements** du bus. Une transition n'a lieu que si le couple (état courant, événement) figure dans la table des transitions ; sinon `InvalidTransition` est levée.

```mermaid
stateDiagram-v2
    [*] --> NOUVELLE : session.started

    NOUVELLE --> EN_COURS_BOT : message.received

    EN_COURS_BOT --> CLARIFICATION : nlu.low_confidence
    CLARIFICATION --> EN_COURS_BOT : nlu.understood
    CLARIFICATION --> EN_ATTENTE_AGENT : nlu.low_confidence (2e, RM1)

    EN_COURS_BOT --> EN_ATTENTE_AGENT : escalation.requested (RM1)
    CLARIFICATION --> EN_ATTENTE_AGENT : escalation.requested (RM1)

    EN_ATTENTE_AGENT --> EN_COURS_AGENT : agent.assigned (RM2)

    EN_COURS_BOT --> RESOLUE : conversation.closed (au revoir, ou le client termine)
    CLARIFICATION --> RESOLUE : conversation.closed (au revoir, ou le client termine)
    EN_COURS_AGENT --> RESOLUE : conversation.closed (agent)

    RESOLUE --> FERMEE : feedback.submitted
    RESOLUE --> FERMEE : session.timeout

    NOUVELLE --> ABANDONNEE : session.timeout (RM3)
    EN_COURS_BOT --> ABANDONNEE : session.timeout (RM3)
    CLARIFICATION --> ABANDONNEE : session.timeout (RM3)

    FERMEE --> [*]
    ABANDONNEE --> [*]

    classDef active fill:#e0f2fe,stroke:#0369a1
    classDef terminal fill:#f1f5f9,stroke:#64748b
    class NOUVELLE, EN_COURS_BOT, CLARIFICATION, EN_ATTENTE_AGENT, EN_COURS_AGENT active
    class RESOLUE, FERMEE, ABANDONNEE terminal
```

> En bleu, les états d'une **conversation active** : un client ne peut avoir qu'une seule conversation dans l'un de ces états à la fois (RM4). En gris, les états de fin.

## Description des états

| État | Signification | Qui répond au client | Active (RM4) |
|---|---|---|---|
| `NOUVELLE` | Conversation ouverte, aucun message encore | — | Oui |
| `EN_COURS_BOT` | Le chatbot traite les demandes | Bot | Oui |
| `CLARIFICATION` | Le bot n'a pas compris une fois, il demande de reformuler | Bot | Oui |
| `EN_ATTENTE_AGENT` | Escalade créée, en attente d'un agent | Personne (message d'attente) | Oui |
| `EN_COURS_AGENT` | Un agent a pris la conversation en charge | Agent | Oui |
| `RESOLUE` | Demande traitée, en attente de l'évaluation du client | — | Non |
| `FERMEE` | Conversation terminée et archivée | — | Non |
| `ABANDONNEE` | Le client a quitté l'échange avec l'assistant : aucun message depuis 15 min | — | Non |

## Table des transitions

C'est cette table qui sera codée dans `backend/app/domain/state_machine.py` (`TRANSITIONS: dict[ConversationState, dict[EventType, ConversationState]]`).

| État de départ | Événement | État d'arrivée | Règle |
|---|---|---|---|
| — | `session.started` | `NOUVELLE` | RM4 |
| `NOUVELLE` | `message.received` | `EN_COURS_BOT` | |
| `EN_COURS_BOT` | `nlu.low_confidence` | `CLARIFICATION` | RM1 |
| `EN_COURS_BOT` | `escalation.requested` | `EN_ATTENTE_AGENT` | RM1 |
| `EN_COURS_BOT` | `conversation.closed` | `RESOLUE` | |
| `EN_COURS_BOT` | `session.timeout` | `ABANDONNEE` | RM3 |
| `CLARIFICATION` | `nlu.understood` | `EN_COURS_BOT` | RM1 |
| `CLARIFICATION` | `nlu.low_confidence` | `EN_ATTENTE_AGENT` | RM1 |
| `CLARIFICATION` | `escalation.requested` | `EN_ATTENTE_AGENT` | RM1 |
| `CLARIFICATION` | `conversation.closed` | `RESOLUE` | |
| `CLARIFICATION` | `session.timeout` | `ABANDONNEE` | RM3 |
| `NOUVELLE` | `session.timeout` | `ABANDONNEE` | RM3 |
| `EN_ATTENTE_AGENT` | `agent.assigned` | `EN_COURS_AGENT` | RM2 |
| `EN_COURS_AGENT` | `conversation.closed` | `RESOLUE` | |
| `RESOLUE` | `feedback.submitted` | `FERMEE` | |
| `RESOLUE` | `session.timeout` | `FERMEE` | |

**Événements sans changement d'état.** `message.received`, `message.sent` et `nlu.understood` sont acceptés dans tous les états actifs sans changer l'état (par exemple, un client qui écrit en `EN_COURS_BOT` y reste). Ils sont journalisés mais ne publient pas `conversation.state_changed`.

**Qui peut clôturer.** Le bot, quand il comprend « au revoir ». Le conseiller affecté, ou un administrateur (bouton « Clôturer » dans le détail du journal, avec confirmation, seulement dans les états qui acceptent `conversation.closed`). Et le client lui-même, avec le bouton « Terminer » de son espace, **seulement tant que l'assistant lui répond** (`EN_COURS_BOT`, `CLARIFICATION`). Ce bouton ne passe pas par Rasa : il fonctionne même quand l'assistant est indisponible. Dès qu'un conseiller est attendu ou présent, c'est lui qui clôture. Le client n'est donc jamais bloqué dans une conversation qu'il ne peut ni poursuivre ni quitter (RM4).

**Effets de bord des transitions.**
- Chaque transition publie `conversation.state_changed` et crée une ligne dans `conversation_events` (RM5).
- L'entrée dans `EN_ATTENTE_AGENT` crée une `Escalation` et publie `conversation.escalated`, qui déclenche l'affectation (RM2).
- L'entrée dans `EN_COURS_BOT` depuis `CLARIFICATION` remet `fallback_count` à zéro (RM1).
- `session.timeout` sur une conversation `RESOLUE` la ferme sans évaluation (le client n'a pas noté).
- `session.timeout` n'existe pas en `EN_ATTENTE_AGENT` : une demande transmise reste dans la file jusqu'à ce qu'un conseiller la prenne (RM2), même si le client n'écrit plus.

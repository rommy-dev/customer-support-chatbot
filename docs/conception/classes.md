# Diagramme de classes

**Projet 8 – Chatbot d'assistance client événementiel**

Deux vues complémentaires :
1. le **modèle du domaine** (entités persistées en base, modèles SQLAlchemy) ;
2. le **cœur événementiel** (bus d'événements, machine à états, abonnés), qui ne stocke rien mais orchestre tout.

## 1. Modèle du domaine

```mermaid
classDiagram
    direction LR

    class UserRole {
        <<enumeration>>
        CLIENT
        AGENT
        ADMIN
    }
    class ConversationState {
        <<enumeration>>
        NOUVELLE
        EN_COURS_BOT
        CLARIFICATION
        EN_ATTENTE_AGENT
        EN_COURS_AGENT
        RESOLUE
        FERMEE
        ABANDONNEE
    }
    class MessageSender {
        <<enumeration>>
        CLIENT
        BOT
        AGENT
        SYSTEM
    }
    class EscalationStatus {
        <<enumeration>>
        EN_ATTENTE
        AFFECTEE
        RESOLUE
    }
    class OrderStatus {
        <<enumeration>>
        EN_PREPARATION
        EXPEDIEE
        LIVREE
        ANNULEE
    }

    class User {
        +int id
        +str name
        +str email
        +str password_hash
        +UserRole role
        +bool is_available
        +bool is_active
        +datetime created_at
    }
    class Order {
        +str id
        +int client_id
        +OrderStatus status
        +Decimal amount
        +datetime ordered_at
        +datetime delivered_at
    }
    class Conversation {
        +int id
        +int client_id
        +int agent_id
        +ConversationState state
        +int fallback_count
        +int satisfaction
        +datetime started_at
        +datetime last_activity_at
        +datetime ended_at
        +bool is_active
    }
    class Message {
        +int id
        +int conversation_id
        +MessageSender sender
        +str content
        +str intent
        +float confidence
        +list buttons
        +datetime created_at
    }
    class Escalation {
        +int id
        +int conversation_id
        +int agent_id
        +str reason
        +EscalationStatus status
        +datetime created_at
        +datetime assigned_at
        +datetime resolved_at
    }
    class ConversationEvent {
        +int id
        +int conversation_id
        +str type
        +str actor_role
        +int actor_id
        +dict payload
        +datetime created_at
    }

    User "1" --> "0..*" Order : passe
    User "1" --> "0..*" Conversation : ouvre (client)
    User "0..1" --> "0..*" Conversation : traite (agent)
    User "0..1" --> "0..*" Escalation : est affecté à
    Conversation "1" *-- "0..*" Message : contient
    Conversation "1" *-- "0..*" Escalation : génère
    Conversation "1" *-- "0..*" ConversationEvent : journalise

    User ..> UserRole
    Order ..> OrderStatus
    Conversation ..> ConversationState
    Message ..> MessageSender
    Escalation ..> EscalationStatus
```

**Notes de conception**

- `Conversation.fallback_count` compte les incompréhensions consécutives (RM1). Il repart à zéro dès qu'un message est compris.
- `Conversation.is_active` (propriété) est vrai si l'état n'est ni `RESOLUE`, ni `FERMEE`, ni `ABANDONNEE` (RM4).
- `ConversationEvent` est le **journal** (RM5). `actor_role` vaut `client`, `agent`, `admin` ou `system` ; `actor_id` est vide pour `system`. Pour une transition, `payload` contient `{"from": ..., "to": ...}`.
- La composition (losange plein) signifie que messages, escalades et événements n'existent pas sans leur conversation.
- **Implémentation :**
  - RM4 est aussi garanti en base par un index unique partiel sur `conversations.client_id`, limité aux états actifs.
  - `Order.amount` est un `Numeric(12, 2)` (ariary, sans erreur d'arrondi) et `Order.id` est validé au format `CMD-12345`.
  - `Escalation.reason` prend une valeur de `EscalationReason` (`low_confidence`, `request_human`, `complain`).
  - `ConversationEvent.type` reste un texte libre : ajouter un type d'événement ne demande pas de migration.

## 2. Cœur événementiel

```mermaid
classDiagram
    direction TB

    class EventType {
        <<enumeration>>
        SESSION_STARTED
        MESSAGE_RECEIVED
        MESSAGE_SENT
        NLU_UNDERSTOOD
        NLU_LOW_CONFIDENCE
        ESCALATION_REQUESTED
        CONVERSATION_STATE_CHANGED
        CONVERSATION_ESCALATED
        AGENT_ASSIGNED
        CONVERSATION_CLOSED
        FEEDBACK_SUBMITTED
        SESSION_TIMEOUT
        AGENT_AVAILABILITY_CHANGED
    }
    class Event {
        <<dataclass>>
        +EventType type
        +int conversation_id
        +str actor_role
        +int actor_id
        +dict data
        +datetime ts
    }
    class EventBus {
        -dict subscribers
        +subscribe(type, handler)
        +subscribe_all(handler)
        +publish(event) async
    }
    class ConversationStateMachine {
        +dict TRANSITIONS
        +next_state(state, event_type) ConversationState
        +can_transition(state, event_type) bool
        +apply(state, event_type) Transition
    }
    class InvalidTransition {
        <<exception>>
    }

    class JournalHandler {
        +handle(event) async
    }
    class StateMachineHandler {
        +handle(event) async
    }
    class AssignmentHandler {
        +handle(event) async
    }
    class WebSocketHandler {
        +handle(event) async
    }
    class ConnectionManager {
        -dict rooms
        +connect(ws, peer) async
        +join(ws, room)
        +join_user(user_id, room)
        +broadcast(rooms, message) async
    }
    class SessionWatcher {
        <<module>>
        +expire_idle_conversations() async
        +run_session_watcher() async
    }
    class MessageService {
        <<module>>
        +send_greeting(conversation) async
        +handle_client_message(conversation, client, content) async
        +post_agent_message(conversation, agent, content) async
    }
    class RasaClient {
        +process(sender_id, text, metadata) async RasaResponse
    }

    EventBus --> "0..*" Event : diffuse
    Event --> EventType

    JournalHandler ..|> Handler
    StateMachineHandler ..|> Handler
    AssignmentHandler ..|> Handler
    WebSocketHandler ..|> Handler
    class Handler {
        <<interface>>
        +handle(event) async
    }

    EventBus o-- "0..*" Handler : abonnés
    StateMachineHandler --> ConversationStateMachine : utilise
    ConversationStateMachine ..> InvalidTransition : lève
    WebSocketHandler --> ConnectionManager : utilise

    MessageService --> RasaClient : appelle
    MessageService --> EventBus : publie
    SessionWatcher --> EventBus : publie
    StateMachineHandler --> EventBus : publie state_changed
    AssignmentHandler --> EventBus : publie agent.assigned
```

**Principe (pattern Observer)** : les services **publient** des événements sans connaître leurs consommateurs. Les abonnés (journal, machine à états, affectation, WebSocket) réagissent chacun de leur côté. Ajouter une fonctionnalité, par exemple des statistiques, revient à ajouter un abonné sans modifier le code existant.

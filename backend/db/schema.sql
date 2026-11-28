-- Schéma de la base du chatbot d'assistance client Tsenako (SQLite)
-- Généré par `uv run python -m scripts.export_schema` le 27/11/2026 18:37
-- à partir des migrations Alembic (révision cb8ce4589d7e).
--
-- Création d'une base vide :   sqlite3 chatbot.sqlite < schema.sql
-- Données de démo (≥ 10 lignes par table) : uv run python -m scripts.seed
--
-- Les dates sont stockées en heure de Madagascar (GMT+3), sans fuseau.

PRAGMA foreign_keys = ON;


-- Table users
CREATE TABLE users (
	id INTEGER NOT NULL, 
	name VARCHAR(100) NOT NULL, 
	email VARCHAR(255) NOT NULL, 
	password_hash VARCHAR(255) NOT NULL, 
	role VARCHAR(20) NOT NULL, 
	is_available BOOLEAN NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	created_at DATETIME NOT NULL, 
	CONSTRAINT pk_users PRIMARY KEY (id), 
	CONSTRAINT ck_users_user_role CHECK (role IN ('client', 'agent', 'admin'))
);
CREATE UNIQUE INDEX ix_users_email ON users (email);

-- Table conversations
CREATE TABLE conversations (
	id INTEGER NOT NULL, 
	client_id INTEGER NOT NULL, 
	agent_id INTEGER, 
	state VARCHAR(20) NOT NULL, 
	fallback_count INTEGER NOT NULL, 
	satisfaction INTEGER, 
	started_at DATETIME NOT NULL, 
	last_activity_at DATETIME NOT NULL, 
	ended_at DATETIME, 
	CONSTRAINT pk_conversations PRIMARY KEY (id), 
	CONSTRAINT ck_conversations_fallback_count_positive CHECK (fallback_count >= 0), 
	CONSTRAINT ck_conversations_satisfaction_range CHECK (satisfaction IS NULL OR satisfaction BETWEEN 1 AND 5), 
	CONSTRAINT fk_conversations_agent_id_users FOREIGN KEY(agent_id) REFERENCES users (id) ON DELETE SET NULL, 
	CONSTRAINT fk_conversations_client_id_users FOREIGN KEY(client_id) REFERENCES users (id), 
	CONSTRAINT ck_conversations_conversation_state CHECK (state IN ('NOUVELLE', 'EN_COURS_BOT', 'CLARIFICATION', 'EN_ATTENTE_AGENT', 'EN_COURS_AGENT', 'RESOLUE', 'FERMEE', 'ABANDONNEE'))
);
CREATE INDEX ix_conversations_agent_id ON conversations (agent_id);
CREATE INDEX ix_conversations_client_id ON conversations (client_id);
CREATE INDEX ix_conversations_last_activity_at ON conversations (last_activity_at);
CREATE UNIQUE INDEX ix_conversations_one_active_per_client ON conversations (client_id) WHERE state IN ('CLARIFICATION', 'EN_ATTENTE_AGENT', 'EN_COURS_AGENT', 'EN_COURS_BOT', 'NOUVELLE');
CREATE INDEX ix_conversations_state ON conversations (state);

-- Table orders
CREATE TABLE orders (
	id VARCHAR(9) NOT NULL, 
	client_id INTEGER NOT NULL, 
	status VARCHAR(20) NOT NULL, 
	amount NUMERIC(12, 2) NOT NULL, 
	ordered_at DATETIME NOT NULL, 
	delivered_at DATETIME, 
	CONSTRAINT pk_orders PRIMARY KEY (id), 
	CONSTRAINT ck_orders_amount_positive CHECK (amount >= 0), 
	CONSTRAINT fk_orders_client_id_users FOREIGN KEY(client_id) REFERENCES users (id), 
	CONSTRAINT ck_orders_order_status CHECK (status IN ('en_preparation', 'expediee', 'livree', 'annulee'))
);
CREATE INDEX ix_orders_client_id ON orders (client_id);

-- Table conversation_events
CREATE TABLE conversation_events (
	id INTEGER NOT NULL, 
	conversation_id INTEGER NOT NULL, 
	type VARCHAR(50) NOT NULL, 
	actor_role VARCHAR(20) NOT NULL, 
	actor_id INTEGER, 
	payload JSON NOT NULL, 
	created_at DATETIME NOT NULL, 
	CONSTRAINT pk_conversation_events PRIMARY KEY (id), 
	CONSTRAINT fk_conversation_events_actor_id_users FOREIGN KEY(actor_id) REFERENCES users (id) ON DELETE SET NULL, 
	CONSTRAINT fk_conversation_events_conversation_id_conversations FOREIGN KEY(conversation_id) REFERENCES conversations (id) ON DELETE CASCADE, 
	CONSTRAINT ck_conversation_events_actor_role CHECK (actor_role IN ('client', 'agent', 'admin', 'system'))
);
CREATE INDEX ix_conversation_events_conversation_created ON conversation_events (conversation_id, created_at);
CREATE INDEX ix_conversation_events_type ON conversation_events (type);

-- Table escalations
CREATE TABLE escalations (
	id INTEGER NOT NULL, 
	conversation_id INTEGER NOT NULL, 
	agent_id INTEGER, 
	reason VARCHAR(50) NOT NULL, 
	status VARCHAR(20) NOT NULL, 
	created_at DATETIME NOT NULL, 
	assigned_at DATETIME, 
	resolved_at DATETIME, 
	CONSTRAINT pk_escalations PRIMARY KEY (id), 
	CONSTRAINT fk_escalations_agent_id_users FOREIGN KEY(agent_id) REFERENCES users (id) ON DELETE SET NULL, 
	CONSTRAINT fk_escalations_conversation_id_conversations FOREIGN KEY(conversation_id) REFERENCES conversations (id) ON DELETE CASCADE, 
	CONSTRAINT ck_escalations_escalation_status CHECK (status IN ('en_attente', 'affectee', 'resolue'))
);
CREATE INDEX ix_escalations_agent_id ON escalations (agent_id);
CREATE INDEX ix_escalations_conversation_id ON escalations (conversation_id);
CREATE INDEX ix_escalations_status ON escalations (status);

-- Table messages
CREATE TABLE messages (
	id INTEGER NOT NULL, 
	conversation_id INTEGER NOT NULL, 
	sender VARCHAR(20) NOT NULL, 
	content TEXT NOT NULL, 
	intent VARCHAR(100), 
	confidence DOUBLE, 
	created_at DATETIME NOT NULL, buttons JSON, 
	CONSTRAINT pk_messages PRIMARY KEY (id), 
	CONSTRAINT ck_messages_confidence_range CHECK (confidence IS NULL OR (confidence >= 0 AND confidence <= 1)), 
	CONSTRAINT fk_messages_conversation_id_conversations FOREIGN KEY(conversation_id) REFERENCES conversations (id) ON DELETE CASCADE, 
	CONSTRAINT ck_messages_message_sender CHECK (sender IN ('client', 'bot', 'agent', 'system'))
);
CREATE INDEX ix_messages_conversation_id ON messages (conversation_id);
CREATE INDEX ix_messages_intent ON messages (intent);

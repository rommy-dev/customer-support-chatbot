// Miroir des schémas Pydantic du backend (app/schemas/conversation.py) et de
// l'enveloppe WebSocket (docs/conception/evenements.md, §3).

import type { UserRole } from "@/types/user"

export type ConversationState =
  | "NOUVELLE"
  | "EN_COURS_BOT"
  | "CLARIFICATION"
  | "EN_ATTENTE_AGENT"
  | "EN_COURS_AGENT"
  | "RESOLUE"
  | "FERMEE"
  | "ABANDONNEE"

export type MessageSender = "client" | "bot" | "agent" | "system"

export interface QuickReply {
  title: string
  /** Envoyé tel quel à Rasa, ex. `/ask_faq{"faq_topic": "livraison"}`. */
  payload: string
}

export interface Message {
  id: number
  conversation_id: number
  sender: MessageSender
  content: string
  intent: string | null
  confidence: number | null
  buttons: QuickReply[]
  created_at: string
}

export interface UserSummary {
  id: number
  name: string
  role: UserRole
}

export interface Conversation {
  id: number
  state: ConversationState
  is_active: boolean
  fallback_count: number
  satisfaction: number | null
  client: UserSummary
  agent: UserSummary | null
  started_at: string
  last_activity_at: string
  ended_at: string | null
  /** Première question écrite par le client (historique). */
  preview?: string | null
}

export interface ConversationDetail extends Conversation {
  messages: Message[]
}

/** Enveloppe commune des messages WebSocket, dans les deux sens. */
export interface WsEnvelope<Data = Record<string, unknown>> {
  type: string
  conversation_id: number | null
  data: Data
  ts: string
  actor?: { role: UserRole | "system"; id: number | null }
}

export type EscalationStatus = "en_attente" | "affectee" | "resolue"

/** Miroir de EscalationRead (app/schemas/escalation.py). */
export interface Escalation {
  id: number
  reason: string
  status: EscalationStatus
  agent: UserSummary | null
  conversation: Conversation
  created_at: string
  assigned_at: string | null
  resolved_at: string | null
}

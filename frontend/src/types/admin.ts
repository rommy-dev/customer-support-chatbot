// Miroir des schémas de app/schemas/admin.py.

import type { UserSummary } from "@/types/conversation"
import type { User, UserRole } from "@/types/user"

export interface ConversationEvent {
  id: number
  conversation_id: number
  /** Convention `domaine.action` (docs/conception/evenements.md). */
  type: string
  actor_role: UserRole | "system"
  actor: UserSummary | null
  payload: Record<string, unknown>
  created_at: string
}

export interface CountItem {
  key: string
  count: number
}

export interface PeriodTotals {
  conversations: number
  messages: number
  escalations: number
}

export interface DailyActivity extends PeriodTotals {
  /** AAAA-MM-JJ (heure locale du service). */
  date: string
}

export interface AgentStats {
  id: number
  name: string
  is_available: boolean
  active: number
  handled: number
  resolved: number
  average_satisfaction: number | null
}

export interface Stats {
  conversations: number
  active_conversations: number
  escalated_conversations: number
  /** De 0 à 1. */
  escalation_rate: number
  resolved_conversations: number
  bot_resolved_conversations: number
  average_wait_minutes: number | null
  average_satisfaction: number | null
  ratings: number
  /** Notes de « 1 » à « 5 », zéros compris. */
  satisfaction_distribution: CountItem[]
  analyzed_messages: number
  top_intents: CountItem[]
  escalation_reasons: CountItem[]
  states: CountItem[]
  orders: CountItem[]
  /** `waiting` = `queued` (en file) + `unanswered` (affectés, sans réponse). */
  /** `waiting` : en file, aucun conseiller affecté. `unanswered` : affecté, rien écrit. */
  live: { waiting: number; unanswered: number; with_bot: number; with_agent: number }
  accounts: {
    clients: number
    active_clients: number
    agents: number
    available_agents: number
    admins: number
  }
  agents: AgentStats[]
  activity: { days: number; series: DailyActivity[]; previous: PeriodTotals }
}

/** Miroir de AdminUserRead. */
export interface AdminUser extends User {
  /** Pourquoi le compte ne peut pas être désactivé maintenant (`null` s'il peut l'être). */
  deactivation_blocked: string | null
}

// Miroir de ConversationEventRead (app/schemas/admin.py).

import type { UserSummary } from "@/types/conversation"
import type { UserRole } from "@/types/user"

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

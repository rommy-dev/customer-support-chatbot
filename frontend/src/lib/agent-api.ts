import { api } from "@/lib/api"
import type { Conversation, Escalation } from "@/types/conversation"
import type { User } from "@/types/user"

// Appels réservés aux agents : file d'attente, prise en charge, disponibilité.
export const agentApi = {
  /** File d'attente : escalades sans conseiller, la plus ancienne d'abord. */
  queue: async () =>
    (await api.get<Escalation[]>("/escalations", { params: { status: "en_attente" } })).data,

  /** Conversations affectées au conseiller connecté, les plus récemment actives d'abord. */
  myConversations: async () =>
    (await api.get<Conversation[]>("/conversations", { params: { limit: 50 } })).data,

  take: async (escalationId: number) =>
    (await api.post<Escalation>(`/escalations/${escalationId}/take`)).data,

  setAvailability: async (isAvailable: boolean) =>
    (await api.patch<User>("/agents/me/availability", { is_available: isAvailable })).data,
}

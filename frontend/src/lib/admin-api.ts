import { api } from "@/lib/api"
import type { AdminUser, ConversationEvent, Stats } from "@/types/admin"
import type { Conversation, ConversationState } from "@/types/conversation"
import type { User, UserRole } from "@/types/user"

export interface NewAccount {
  name: string
  email: string
  password: string
  role: UserRole
}

// Appels réservés à l'administrateur : journal (RM5), statistiques et comptes.
export const adminApi = {
  users: async () => (await api.get<AdminUser[]>("/admin/users")).data,

  /** Disponibilité d'un conseiller (RM2), distincte de l'état de son compte. */
  setAgentAvailability: async (id: number, isAvailable: boolean) =>
    (await api.patch<User>(`/admin/users/${id}/availability`, { is_available: isAvailable })).data,

  createUser: async (account: NewAccount) => (await api.post<User>("/admin/users", account)).data,

  setUserActive: async (id: number, isActive: boolean) =>
    (await api.patch<User>(`/admin/users/${id}`, { is_active: isActive })).data,

  /** `days` : période de l'activité jour par jour. */
  stats: async (days: number) => (await api.get<Stats>("/admin/stats", { params: { days } })).data,

  /** Toutes les conversations, la plus récemment active d'abord. */
  conversations: async (params: { state?: ConversationState; limit: number; offset: number }) =>
    (await api.get<Conversation[]>("/conversations", { params })).data,

  events: async (conversationId: number) =>
    (await api.get<ConversationEvent[]>(`/admin/conversations/${conversationId}/events`)).data,
}

import { api } from "@/lib/api"
import type { ConversationEvent } from "@/types/admin"
import type { Conversation, ConversationState } from "@/types/conversation"

// Appels réservés à l'administrateur : journal des conversations (RM5).
export const adminApi = {
  /** Toutes les conversations, la plus récemment active d'abord. */
  conversations: async (params: { state?: ConversationState; limit: number; offset: number }) =>
    (await api.get<Conversation[]>("/conversations", { params })).data,

  events: async (conversationId: number) =>
    (await api.get<ConversationEvent[]>(`/admin/conversations/${conversationId}/events`)).data,
}

import { api } from "@/lib/api"
import type { Conversation, ConversationDetail, Message } from "@/types/conversation"

// Appels aux routes /api/conversations du backend.
export const conversationApi = {
  /** Ouvre une conversation, ou renvoie la conversation active avec son historique (RM4). */
  open: async () => (await api.post<ConversationDetail>("/conversations")).data,

  /** Conversations du client, la plus récemment active d'abord. */
  listMine: async (limit = 1) =>
    (await api.get<Conversation[]>("/conversations", { params: { limit } })).data,

  /**
   * Conversation à afficher en arrivant : la dernière si elle est active ou attend
   * encore l'évaluation du client, sinon une nouvelle (RM4).
   */
  resumeOrOpen: async () => {
    const [latest] = await conversationApi.listMine(1)
    const awaitingFeedback = latest?.state === "RESOLUE" && latest.satisfaction === null
    if (latest && (latest.is_active || awaitingFeedback)) return conversationApi.get(latest.id)
    return conversationApi.open()
  },

  get: async (id: number) => (await api.get<ConversationDetail>(`/conversations/${id}`)).data,

  /** Message du client : la réponse contient son message puis les réponses du bot. */
  sendMessage: async (id: number, content: string) =>
    (await api.post<Message[]>(`/conversations/${id}/messages`, { content })).data,

  /** Le client termine lui-même (tant que seul l'assistant répond). */
  close: async (id: number) =>
    (await api.post<Conversation>(`/conversations/${id}/close`)).data,

  submitFeedback: async (id: number, satisfaction: number) =>
    (await api.post<Conversation>(`/conversations/${id}/feedback`, { satisfaction })).data,
}

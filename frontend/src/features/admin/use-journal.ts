import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { useCallback } from "react"
import { toast } from "sonner"

import { useWebSocket } from "@/hooks/use-websocket"
import { adminApi } from "@/lib/admin-api"
import { getApiErrorMessage } from "@/lib/api"
import { conversationApi } from "@/lib/conversation-api"
import type { ConversationState, WsEnvelope } from "@/types/conversation"

export const PAGE_SIZE = 20

const KEYS = {
  all: ["admin"] as const,
  stats: (days: number) => ["admin", "stats", days] as const,
  list: (state: ConversationState | undefined, page: number) => ["admin", "conversations", state ?? "all", page] as const,
  conversation: (id: number) => ["admin", "conversation", id] as const,
  events: (id: number) => ["admin", "events", id] as const,
}

/**
 * Journal en direct : la salle `role:admin` signale ouvertures, changements d'état,
 * affectations et clôtures ; on relit alors ce qui est affiché.
 */
export function useAdminRealtime() {
  const queryClient = useQueryClient()
  const onEvent = useCallback(
    (event: WsEnvelope) => {
      // `connection.ready` : après une coupure, des événements ont pu être manqués.
      if (event.type === "connection.ready" || event.conversation_id !== null) {
        void queryClient.invalidateQueries({ queryKey: KEYS.all })
      }
    },
    [queryClient],
  )
  return useWebSocket(onEvent)
}

/** Une page du journal. On demande une ligne de plus pour savoir s'il y a une page suivante. */
export function useJournal(state: ConversationState | undefined, page: number) {
  return useQuery({
    queryKey: KEYS.list(state, page),
    queryFn: () => adminApi.conversations({ state, limit: PAGE_SIZE + 1, offset: page * PAGE_SIZE }),
    placeholderData: keepPreviousData,
  })
}

export function useConversationJournal(conversationId: number) {
  const conversation = useQuery({
    queryKey: KEYS.conversation(conversationId),
    queryFn: () => conversationApi.get(conversationId),
  })
  const events = useQuery({
    queryKey: KEYS.events(conversationId),
    queryFn: () => adminApi.events(conversationId),
  })
  return { conversation, events }
}

/** Clôture par l'administrateur (conversation.closed, `closed_by: admin`). */
export function useCloseConversation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (conversationId: number) => conversationApi.close(conversationId),
    onSuccess: () => {
      toast.success("Conversation clôturée")
      void queryClient.invalidateQueries({ queryKey: KEYS.all })
    },
    onError: (error) =>
      toast.error("Impossible de clôturer la conversation", { description: getApiErrorMessage(error) }),
  })
}

/** `staleTime: 0` : les intentions changent sans événement dans la salle admin, on relit à chaque visite. */
export function useStats(days: number) {
  return useQuery({
    queryKey: KEYS.stats(days),
    queryFn: () => adminApi.stats(days),
    staleTime: 0,
    // La réponse d'un conseiller n'est pas diffusée à la salle admin : on relit régulièrement.
    refetchInterval: 15_000,
    placeholderData: keepPreviousData, // changer de période ne vide pas l'écran
  })
}

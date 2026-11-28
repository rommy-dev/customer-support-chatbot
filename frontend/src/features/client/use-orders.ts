import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { toast } from "sonner"

import { api, getApiErrorMessage } from "@/lib/api"
import { conversationApi } from "@/lib/conversation-api"
import type { ConversationDetail } from "@/types/conversation"
import type { Order } from "@/types/order"

import { mergeMessages } from "./conversation-model"
import { trackMessage } from "./orders-model"
import { CLIENT_CONVERSATION_KEY } from "./use-client-conversation"

/** Commandes du client connecté, les plus récentes d'abord. */
export function useOrders() {
  return useQuery({
    queryKey: ["client-orders"],
    queryFn: async () => (await api.get<Order[]>("/orders")).data,
  })
}

/**
 * « Suivre » : pose la question à l'assistant à la place du client, dans la conversation
 * en cours, ou dans une nouvelle si la précédente est terminée (RM4).
 */
export function useTrackOrder() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (orderId: string) => {
      let conversation = queryClient.getQueryData<ConversationDetail>(CLIENT_CONVERSATION_KEY)
      if (!conversation?.is_active) {
        conversation = await conversationApi.open()
        queryClient.setQueryData<ConversationDetail>(CLIENT_CONVERSATION_KEY, conversation)
      }
      const messages = await conversationApi.sendMessage(conversation.id, trackMessage(orderId))
      return { id: conversation.id, messages }
    },
    onSuccess: ({ id, messages }) =>
      queryClient.setQueryData<ConversationDetail>(CLIENT_CONVERSATION_KEY, (current) =>
        current?.id === id ? { ...current, messages: mergeMessages(current.messages, messages) } : current,
      ),
    onError: (error) => {
      toast.error("Demande de suivi non envoyée", { description: getApiErrorMessage(error) })
      // L'état de la conversation a pu changer entre-temps.
      void queryClient.invalidateQueries({ queryKey: CLIENT_CONVERSATION_KEY })
    },
  })
}

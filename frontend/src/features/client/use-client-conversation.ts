import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { useCallback, useEffect, useRef, useState } from "react"
import { toast } from "sonner"

import { getApiErrorMessage } from "@/lib/api"
import { conversationApi } from "@/lib/conversation-api"
import { useWebSocket } from "@/hooks/use-websocket"
import type { ConversationDetail, WsEnvelope } from "@/types/conversation"

import { BOT_STATES, ENDED_STATES, applyRealtimeEvent, mergeMessages } from "./conversation-model"

export const CLIENT_CONVERSATION_KEY = ["client-conversation"] as const

/**
 * « Nouvelle conversation » (fin de conversation, menu latéral) : un client n'a qu'une
 * conversation active à la fois (RM4). Si la sienne est encore ouverte, on la garde
 * et on le lui dit, au lieu d'en ouvrir une seconde.
 */
export function useStartNewConversation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async () => {
      const current = queryClient.getQueryData<ConversationDetail>(CLIENT_CONVERSATION_KEY)
      if (current && !ENDED_STATES.includes(current.state)) return { fresh: current, kept: true }
      return { fresh: await conversationApi.open(), kept: false }
    },
    onSuccess: ({ fresh, kept }) => {
      queryClient.setQueryData<ConversationDetail>(CLIENT_CONVERSATION_KEY, fresh)
      if (kept) {
        toast.info("Votre conversation en cours reste ouverte", {
          description: "Une seule conversation à la fois : continuez-la ci-dessous.",
        })
      }
    },
    onError: (error) =>
      toast.error("Impossible d'ouvrir une conversation", { description: getApiErrorMessage(error) }),
  })
}

/** L'agent n'a rien envoyé depuis ce délai : on retire l'indicateur de saisie. */
const TYPING_TIMEOUT_MS = 6000
/** Le client tape : on le signale au plus toutes les 3 s. */
const TYPING_THROTTLE_MS = 3000

/**
 * Conversation du client connecté : ouverture ou reprise (RM4), envoi des messages,
 * mises à jour en temps réel, évaluation et nouvelle conversation.
 */
export function useClientConversation() {
  const queryClient = useQueryClient()
  const [agentTyping, setAgentTyping] = useState(false)
  const typingTimer = useRef<ReturnType<typeof setTimeout>>(undefined)
  const readyCount = useRef(0)

  const query = useQuery({
    queryKey: CLIENT_CONVERSATION_KEY,
    queryFn: conversationApi.resumeOrOpen,
    staleTime: Number.POSITIVE_INFINITY,
    refetchOnReconnect: false,
  })
  const conversation = query.data

  const setConversation = useCallback(
    (update: (current: ConversationDetail | undefined) => ConversationDetail | undefined) =>
      queryClient.setQueryData<ConversationDetail>(CLIENT_CONVERSATION_KEY, update),
    [queryClient],
  )

  const resync = useCallback(async () => {
    const current = queryClient.getQueryData<ConversationDetail>(CLIENT_CONVERSATION_KEY)
    if (!current) return
    try {
      const fresh = await conversationApi.get(current.id)
      setConversation(() => fresh)
    } catch {
      // la prochaine reconnexion réessaiera
    }
  }, [queryClient, setConversation])

  const onEvent = useCallback(
    (event: WsEnvelope) => {
      if (event.type === "connection.ready") {
        // Après une coupure, des événements ont pu être manqués : on relit tout.
        if (readyCount.current > 0) void resync()
        readyCount.current += 1
        return
      }
      // Indicateur de saisie : relayé par le serveur, l'auteur est dans `data.role`.
      if (event.type === "typing.start" || event.type === "typing.stop") {
        if ((event.data as { role?: string }).role !== "agent") return
        clearTimeout(typingTimer.current)
        setAgentTyping(event.type === "typing.start")
        if (event.type === "typing.start") {
          typingTimer.current = setTimeout(() => setAgentTyping(false), TYPING_TIMEOUT_MS)
        }
        return
      }
      if (event.type === "message.sent" && event.actor?.role === "agent") setAgentTyping(false)
      setConversation((current) => applyRealtimeEvent(current, event))
    },
    [resync, setConversation],
  )

  const { status, send } = useWebSocket(onEvent)
  useEffect(() => () => clearTimeout(typingTimer.current), [])

  const sendMessage = useMutation({
    mutationFn: ({ id, content }: { id: number; content: string }) =>
      conversationApi.sendMessage(id, content),
    onSuccess: (messages) =>
      setConversation((current) =>
        current ? { ...current, messages: mergeMessages(current.messages, messages) } : current,
      ),
    onError: (error) => {
      toast.error("Message non envoyé", { description: getApiErrorMessage(error) })
      void resync() // l'état a pu changer (ex. conversation fermée entre-temps)
    },
  })

  const submitFeedback = useMutation({
    mutationFn: ({ id, satisfaction }: { id: number; satisfaction: number }) =>
      conversationApi.submitFeedback(id, satisfaction),
    onSuccess: (updated) =>
      setConversation((current) => (current ? { ...current, ...updated } : current)),
    onError: (error) => toast.error("Avis non enregistré", { description: getApiErrorMessage(error) }),
  })

  const startNew = useStartNewConversation()

  const lastTyping = useRef(0)
  const notifyTyping = useCallback(
    (typing: boolean) => {
      // Utile seulement quand un conseiller est là pour le voir.
      if (!conversation || conversation.state !== "EN_COURS_AGENT") return
      const now = Date.now()
      if (typing && now - lastTyping.current < TYPING_THROTTLE_MS) return
      lastTyping.current = typing ? now : 0
      send({ type: typing ? "typing.start" : "typing.stop", conversation_id: conversation.id })
    },
    [conversation, send],
  )

  const pendingText = sendMessage.isPending ? sendMessage.variables?.content ?? null : null

  return {
    conversation,
    isLoading: query.isPending,
    loadError: query.error,
    retryLoad: () => void query.refetch(),
    connection: status,
    agentTyping,
    /** Message du client en cours d'envoi, affiché tout de suite (envoi optimiste). */
    pendingText,
    /** L'assistant prépare sa réponse (le message a été envoyé, Rasa n'a pas répondu). */
    botThinking: pendingText !== null && !!conversation && BOT_STATES.includes(conversation.state),
    send: (content: string) => {
      if (!conversation) return
      notifyTyping(false)
      sendMessage.mutate({ id: conversation.id, content })
    },
    notifyTyping,
    submitFeedback: (satisfaction: number) =>
      conversation && submitFeedback.mutate({ id: conversation.id, satisfaction }),
    feedbackPending: submitFeedback.isPending,
    startNew: () => startNew.mutate(),
    startingNew: startNew.isPending,
  }
}

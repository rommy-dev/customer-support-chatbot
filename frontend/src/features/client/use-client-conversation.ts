import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { useCallback, useEffect, useRef, useState } from "react"
import { toast } from "sonner"

import { getApiErrorMessage } from "@/lib/api"
import { conversationApi } from "@/lib/conversation-api"
import { useWebSocket } from "@/hooks/use-websocket"
import type { ConversationDetail, WsEnvelope } from "@/types/conversation"

import {
  AGENT_STATES,
  BOT_STATES,
  CLIENT_CLOSABLE_STATES,
  applyRealtimeEvent,
  mergeMessages,
} from "./conversation-model"

export const CLIENT_CONVERSATION_KEY = ["client-conversation"] as const

/** Requête de la conversation affichée, partagée par la page et le menu latéral. */
export const clientConversationQuery = {
  queryKey: CLIENT_CONVERSATION_KEY,
  queryFn: conversationApi.resumeOrOpen,
  staleTime: Number.POSITIVE_INFINITY,
  refetchOnReconnect: false,
} as const

/**
 * Terminer et recommencer, sans passer par Rasa ni dire « au revoir ».
 *
 * - le client termine lui-même tant que seul l'assistant répond (`canEnd`) ;
 * - avec un conseiller (`withAgent`), c'est le conseiller qui clôture ;
 * - « Nouvelle conversation » termine d'abord la conversation en cours si besoin,
 *   puis en ouvre une (RM4 : jamais deux conversations actives).
 */
export function useConversationControls() {
  const queryClient = useQueryClient()
  const { data: conversation } = useQuery(clientConversationQuery)
  const state = conversation?.state

  const end = useMutation({
    mutationFn: (id: number) => conversationApi.close(id),
    onSuccess: (updated) =>
      queryClient.setQueryData<ConversationDetail>(CLIENT_CONVERSATION_KEY, (current) =>
        current && current.id === updated.id ? { ...current, ...updated } : current,
      ),
    onError: (error) =>
      toast.error("Impossible de terminer la conversation", { description: getApiErrorMessage(error) }),
  })

  const open = useMutation({
    mutationFn: conversationApi.open,
    onSuccess: (fresh) => queryClient.setQueryData<ConversationDetail>(CLIENT_CONVERSATION_KEY, fresh),
    onError: (error) =>
      toast.error("Impossible d'ouvrir une conversation", { description: getApiErrorMessage(error) }),
  })

  const canEnd = !!state && CLIENT_CLOSABLE_STATES.includes(state)

  return {
    conversation,
    canEnd,
    withAgent: !!state && AGENT_STATES.includes(state),
    /** Conversation tout juste ouverte : rien à recommencer. */
    isFresh: state === "NOUVELLE",
    endConversation: async () => {
      if (!conversation || !canEnd) return
      await end.mutateAsync(conversation.id).catch(() => undefined)
    },
    startNew: async () => {
      try {
        if (conversation && canEnd) await end.mutateAsync(conversation.id)
        await open.mutateAsync()
      } catch {
        // l'erreur est déjà affichée par le toast de la mutation
      }
    },
    ending: end.isPending,
    starting: open.isPending || end.isPending,
  }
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

  const query = useQuery(clientConversationQuery)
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
  // Retour sur l'écran (après avoir relu une ancienne conversation) : des messages ont pu
  // arriver entre-temps. Sans conversation en cache, `resync` ne fait rien.
  useEffect(() => {
    void resync()
  }, [resync])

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

  const controls = useConversationControls()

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
    startNew: () => void controls.startNew(),
    startingNew: controls.starting,
    canEnd: controls.canEnd,
    endConversation: controls.endConversation,
    ending: controls.ending,
  }
}

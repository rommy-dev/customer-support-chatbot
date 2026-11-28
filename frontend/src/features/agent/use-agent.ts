import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react"
import { useNavigate } from "react-router"
import { toast } from "sonner"

import { applyRealtimeEvent, mergeMessages } from "@/features/client/conversation-model"
import { useWebSocket } from "@/hooks/use-websocket"
import { agentApi } from "@/lib/agent-api"
import { getApiErrorMessage } from "@/lib/api"
import { conversationApi } from "@/lib/conversation-api"
import { useAuthStore } from "@/stores/auth-store"
import type { ConversationDetail, WsEnvelope } from "@/types/conversation"

import { isMineToAnswer } from "./agent-model"

export const AGENT_KEYS = {
  queue: ["agent", "queue"] as const,
  mine: ["agent", "conversations"] as const,
  conversation: (id: number) => ["agent", "conversation", id] as const,
}

/** Événements qui changent la file ou la liste des conversations du conseiller. */
const LIST_EVENTS = new Set([
  "conversation.escalated",
  "agent.assigned",
  "conversation.state_changed",
  "conversation.closed",
  "session.timeout",
])

const TYPING_TIMEOUT_MS = 6000
const TYPING_THROTTLE_MS = 3000

/**
 * Temps réel de l'espace agent, branché une seule fois dans le layout :
 * met à jour la file, les conversations et le fil ouvert, et prévient le conseiller
 * quand une conversation lui est affectée automatiquement (RM2).
 */
export function useAgentRealtime() {
  const queryClient = useQueryClient()
  const navigate = useNavigate()
  const me = useAuthStore((state) => state.user)
  const setUser = useAuthStore((state) => state.setUser)
  const readyCount = useRef(0)

  const onEvent = useCallback(
    (event: WsEnvelope) => {
      if (event.type === "connection.ready") {
        // Après une coupure, des événements ont pu être manqués : on relit tout.
        if (readyCount.current > 0) void queryClient.invalidateQueries({ queryKey: ["agent"] })
        readyCount.current += 1
        return
      }
      const data = event.data as { agent_id?: number; is_available?: boolean }
      if (event.type === "agent.availability_changed" && me && data.agent_id === me.id) {
        setUser({ ...me, is_available: Boolean(data.is_available) })
        return
      }
      if (LIST_EVENTS.has(event.type)) {
        void queryClient.invalidateQueries({ queryKey: AGENT_KEYS.queue })
        void queryClient.invalidateQueries({ queryKey: AGENT_KEYS.mine })
      }
      if (
        event.type === "agent.assigned" &&
        me &&
        data.agent_id === me.id &&
        event.actor?.role === "system" &&
        event.conversation_id
      ) {
        const conversationId = event.conversation_id
        toast.info("Une conversation vous a été affectée", {
          action: { label: "Ouvrir", onClick: () => navigate(`/agent/conversations/${conversationId}`) },
        })
      }
      // Fil ouvert : nouveaux messages et changements d'état.
      queryClient.setQueriesData<ConversationDetail>({ queryKey: ["agent", "conversation"] }, (current) =>
        applyRealtimeEvent(current, event),
      )
    },
    [me, navigate, queryClient, setUser],
  )

  return useWebSocket(onEvent)
}

export function useQueue() {
  return useQuery({ queryKey: AGENT_KEYS.queue, queryFn: agentApi.queue, staleTime: 10_000 })
}

export function useMyConversations() {
  return useQuery({ queryKey: AGENT_KEYS.mine, queryFn: agentApi.myConversations, staleTime: 10_000 })
}

/** Disponibilité du conseiller (RM2) : disponible, il reçoit les escalades automatiquement. */
export function useAvailability() {
  const user = useAuthStore((state) => state.user)
  const setUser = useAuthStore((state) => state.setUser)
  const mutation = useMutation({
    mutationFn: agentApi.setAvailability,
    onSuccess: (updated) => setUser(updated),
    onError: (error) => toast.error("Disponibilité non modifiée", { description: getApiErrorMessage(error) }),
  })
  return {
    isAvailable: Boolean(user?.is_available),
    setAvailable: (value: boolean) => mutation.mutate(value),
    pending: mutation.isPending,
  }
}

/** Une conversation ouverte par le conseiller : lecture, prise en charge, réponse, clôture. */
export function useAgentConversation(conversationId: number) {
  const queryClient = useQueryClient()
  const me = useAuthStore((state) => state.user)
  const key = AGENT_KEYS.conversation(conversationId)
  const [clientTyping, setClientTyping] = useState(false)
  const typingTimer = useRef<ReturnType<typeof setTimeout>>(undefined)

  const query = useQuery({
    queryKey: key,
    queryFn: () => conversationApi.get(conversationId),
    staleTime: Number.POSITIVE_INFINITY,
  })
  const conversation = query.data
  const queue = useQueue()
  const escalation = queue.data?.find((item) => item.conversation.id === conversationId)

  const merge = useCallback(
    (update: Partial<ConversationDetail>) =>
      queryClient.setQueryData<ConversationDetail>(key, (current) => (current ? { ...current, ...update } : current)),
    [key, queryClient],
  )

  // Indicateur de saisie du client (relayé par le serveur dans la salle de la conversation).
  const onEvent = useCallback(
    (event: WsEnvelope) => {
      if (event.conversation_id !== conversationId) return
      if (event.type === "typing.start" || event.type === "typing.stop") {
        if ((event.data as { role?: string }).role !== "client") return
        clearTimeout(typingTimer.current)
        setClientTyping(event.type === "typing.start")
        if (event.type === "typing.start") {
          typingTimer.current = setTimeout(() => setClientTyping(false), TYPING_TIMEOUT_MS)
        }
      } else if (event.type === "message.received") {
        setClientTyping(false)
      }
    },
    [conversationId],
  )
  const { status, send: wsSend } = useWebSocket(onEvent)
  useEffect(() => () => clearTimeout(typingTimer.current), [])

  // Conversation en attente consultée avant la prise en charge : on suit sa salle en direct.
  // Après la prise en charge, le serveur garde le conseiller dans la salle : on ne la quitte pas.
  const mine = conversation ? isMineToAnswer(conversation, me?.id) : false
  const mineRef = useRef(mine)
  // Effet de layout : mis à jour avant le nettoyage de l'effet ci-dessous, qui lit ce ref.
  useLayoutEffect(() => {
    mineRef.current = mine
  }, [mine])
  useEffect(() => {
    if (status !== "open" || mine) return
    wsSend({ type: "conversation.join", conversation_id: conversationId })
    return () => {
      if (!mineRef.current) wsSend({ type: "conversation.leave", conversation_id: conversationId })
    }
  }, [conversationId, mine, status, wsSend])

  const take = useMutation({
    mutationFn: async () => {
      const target = escalation ?? (await agentApi.queue()).find((item) => item.conversation.id === conversationId)
      if (!target) throw new Error("Cette conversation n'est plus dans la file d'attente.")
      return agentApi.take(target.id)
    },
    onSuccess: (taken) => {
      merge(taken.conversation)
      void queryClient.invalidateQueries({ queryKey: AGENT_KEYS.queue })
      void queryClient.invalidateQueries({ queryKey: AGENT_KEYS.mine })
    },
    onError: (error) => {
      toast.error("Prise en charge impossible", {
        description: error instanceof Error && !("isAxiosError" in error) ? error.message : getApiErrorMessage(error),
      })
      void query.refetch()
      void queryClient.invalidateQueries({ queryKey: AGENT_KEYS.queue })
    },
  })

  const sendMessage = useMutation({
    mutationFn: (content: string) => conversationApi.sendMessage(conversationId, content),
    onSuccess: (messages) =>
      queryClient.setQueryData<ConversationDetail>(key, (current) =>
        current ? { ...current, messages: mergeMessages(current.messages, messages) } : current,
      ),
    onError: (error) => {
      toast.error("Message non envoyé", { description: getApiErrorMessage(error) })
      void query.refetch()
    },
  })

  const close = useMutation({
    mutationFn: () => conversationApi.close(conversationId),
    onSuccess: (updated) => {
      merge(updated)
      void queryClient.invalidateQueries({ queryKey: AGENT_KEYS.mine })
    },
    onError: (error) => toast.error("Clôture impossible", { description: getApiErrorMessage(error) }),
  })

  const lastTyping = useRef(0)
  const notifyTyping = useCallback(
    (typing: boolean) => {
      if (!mine) return
      const now = Date.now()
      if (typing && now - lastTyping.current < TYPING_THROTTLE_MS) return
      lastTyping.current = typing ? now : 0
      wsSend({ type: typing ? "typing.start" : "typing.stop", conversation_id: conversationId })
    },
    [conversationId, mine, wsSend],
  )

  return {
    conversation,
    isLoading: query.isPending,
    loadError: query.error,
    retryLoad: () => void query.refetch(),
    connection: status,
    mine,
    escalation,
    clientTyping,
    pendingText: sendMessage.isPending ? sendMessage.variables ?? null : null,
    send: (content: string) => {
      notifyTyping(false)
      sendMessage.mutate(content)
    },
    notifyTyping,
    take: () => take.mutate(),
    taking: take.isPending,
    close: () => close.mutate(),
    closing: close.isPending,
  }
}

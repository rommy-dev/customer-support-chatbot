// Règles d'affichage de la conversation, sans React : faciles à tester.

import type {
  ConversationDetail,
  ConversationState,
  Message,
  QuickReply,
  WsEnvelope,
} from "@/types/conversation"

/** États où l'assistant répond (les boutons de réponse rapide ont un sens). */
export const BOT_STATES: ConversationState[] = ["NOUVELLE", "EN_COURS_BOT", "CLARIFICATION"]
/** États où le client peut terminer lui-même : seul l'assistant lui répond. */
export const CLIENT_CLOSABLE_STATES: ConversationState[] = ["EN_COURS_BOT", "CLARIFICATION"]
/** États où un conseiller est attendu ou présent : c'est lui qui clôture. */
export const AGENT_STATES: ConversationState[] = ["EN_ATTENTE_AGENT", "EN_COURS_AGENT"]
/** États où le client ne peut plus écrire. */
export const ENDED_STATES: ConversationState[] = ["RESOLUE", "FERMEE", "ABANDONNEE"]

/** Fusionne des messages sans doublon (REST et WebSocket livrent les mêmes), dans l'ordre. */
export function mergeMessages(current: Message[], incoming: Message[]): Message[] {
  const byId = new Map(current.map((message) => [message.id, message]))
  for (const message of incoming) byId.set(message.id, message)
  return [...byId.values()].sort((a, b) => a.id - b.id)
}

const CONVERSATION_EVENTS = new Set([
  "conversation.state_changed",
  "agent.assigned",
  "conversation.closed",
  "session.timeout",
])

/** Applique un événement WebSocket à la conversation en cache. */
export function applyRealtimeEvent(
  current: ConversationDetail | undefined,
  event: WsEnvelope,
): ConversationDetail | undefined {
  if (!current || event.conversation_id !== current.id) return current
  const data = event.data as { message?: Message; conversation?: Omit<ConversationDetail, "messages"> }

  if ((event.type === "message.received" || event.type === "message.sent") && data.message) {
    return { ...current, messages: mergeMessages(current.messages, [data.message]) }
  }
  if (CONVERSATION_EVENTS.has(event.type) && data.conversation) {
    return { ...current, ...data.conversation, messages: current.messages }
  }
  return current
}

/**
 * Texte affiché d'un message. Un bouton de réponse rapide envoie un *payload* Rasa
 * (`/ask_faq{...}`) : on affiche le titre du bouton, retrouvé dans l'historique.
 */
export function displayContent(message: Message, titles: Map<string, string>): string {
  if (message.sender === "client" && message.content.startsWith("/")) {
    return titles.get(message.content) ?? message.content
  }
  return message.content
}

/** Bouton « Parler à un conseiller » : escalade directe côté backend, même sans Rasa. */
export const REQUEST_HUMAN: QuickReply = { title: "Parler à un conseiller", payload: "/request_human" }

export function payloadTitles(messages: Message[]): Map<string, string> {
  const titles = new Map<string, string>([[REQUEST_HUMAN.payload, REQUEST_HUMAN.title]])
  for (const message of messages) {
    for (const button of message.buttons) titles.set(button.payload, button.title)
  }
  return titles
}

export function firstName(name: string): string {
  return name.trim().split(/\s+/)[0] ?? name
}

export type SpeakerKind = "bot" | "waiting" | "agent" | "ended"

export interface Speaker {
  kind: SpeakerKind
  title: string
  subtitle: string
}

/** Bandeau d'état : qui répond au client en ce moment. */
export function speakerFor(conversation: Pick<ConversationDetail, "state" | "agent">): Speaker {
  switch (conversation.state) {
    case "NOUVELLE":
    case "EN_COURS_BOT":
      return { kind: "bot", title: "Assistant Tsenako", subtitle: "Réponses préparées, en français" }
    case "CLARIFICATION":
      return {
        kind: "bot",
        title: "Assistant Tsenako",
        subtitle: "Reformulez votre question, ou demandez un conseiller",
      }
    case "EN_ATTENTE_AGENT":
      return {
        kind: "waiting",
        title: "En attente d'un conseiller",
        subtitle: "Le premier conseiller libre reprend la conversation",
      }
    case "EN_COURS_AGENT":
      return {
        kind: "agent",
        title: conversation.agent?.name ?? "Un conseiller",
        subtitle: "Service client Tsenako, tout l'échange lui a été transmis",
      }
    case "RESOLUE":
      // Sans conseiller, c'est le client (bouton « Terminer ») ou un « au revoir » qui a
      // terminé : on ne prétend pas que la demande a été traitée.
      return conversation.agent
        ? {
            kind: "ended",
            title: "Demande traitée",
            subtitle: `Clôturée par ${firstName(conversation.agent.name)}`,
          }
        : { kind: "ended", title: "Conversation terminée", subtitle: "Échange avec l'assistant" }
    case "FERMEE":
      return { kind: "ended", title: "Conversation terminée", subtitle: "Merci d'avoir contacté Tsenako" }
    case "ABANDONNEE":
      return {
        kind: "ended",
        title: "Conversation fermée",
        subtitle: "Fermée après une période sans message",
      }
  }
}

export type TimelineItem =
  | { kind: "message"; message: Message; label: string | null; text: string; showTime: boolean }
  | { kind: "event"; id: string; text: string; icon: "headset" | "info" | "check" }

/**
 * Fil de la conversation : les messages, regroupés par auteur, plus les lignes
 * d'événement (arrivée du conseiller, transmission, fin, messages système).
 */
export function buildTimeline(
  conversation: ConversationDetail,
  viewer: "client" | "agent" = "client",
): TimelineItem[] {
  const titles = payloadTitles(conversation.messages)
  const items: TimelineItem[] = []
  const agentName = conversation.agent ? firstName(conversation.agent.name) : null
  let agentJoined = false
  const messages = conversation.messages

  messages.forEach((message, index) => {
    if (message.sender === "system") {
      items.push({ kind: "event", id: `system-${message.id}`, text: message.content, icon: "info" })
      return
    }
    if (message.sender === "agent" && !agentJoined) {
      agentJoined = true
      items.push({
        kind: "event",
        id: `joined-${message.id}`,
        text: `${agentName ?? "Un conseiller"} a rejoint la conversation`,
        icon: "headset",
      })
    }
    const previous = messages[index - 1]
    const next = messages[index + 1]
    const startsRun = !previous || previous.sender !== message.sender
    const endsRun = !next || next.sender !== message.sender
    let label: string | null = null
    if (viewer === "client") {
      if (startsRun && message.sender === "bot" && agentJoined) label = "Assistant"
      if (startsRun && message.sender === "agent") label = agentName ?? "Conseiller"
    } else {
      // Le conseiller lit tout l'échange : on nomme le client et l'assistant ; ses messages sont à droite.
      if (startsRun && message.sender === "client") label = firstName(conversation.client.name)
      if (startsRun && message.sender === "bot") label = "Assistant"
    }
    items.push({ kind: "message", message, label, text: displayContent(message, titles), showTime: endsRun })
  })

  if (conversation.state === "EN_ATTENTE_AGENT") {
    items.push({ kind: "event", id: "waiting", text: "Conversation transmise à un conseiller", icon: "headset" })
  } else if (conversation.state === "EN_COURS_AGENT" && !agentJoined) {
    items.push({
      kind: "event",
      id: "joined",
      text: `${agentName ?? "Un conseiller"} a rejoint la conversation`,
      icon: "headset",
    })
  } else if (conversation.state === "FERMEE" || conversation.state === "RESOLUE") {
    items.push({ kind: "event", id: "ended", text: "Conversation terminée", icon: "check" })
  }
  return items
}

/**
 * Réponses rapides proposées : celles du dernier message du bot. Après une
 * incompréhension ou un message système (assistant indisponible), on ajoute
 * « Parler à un conseiller » : l'humain reste à un clic.
 */
export function currentQuickReplies(conversation: ConversationDetail): QuickReply[] {
  const last = conversation.messages.at(-1)
  if (!last || !BOT_STATES.includes(conversation.state)) return []
  if (last.sender === "system") return [REQUEST_HUMAN]
  if (last.sender !== "bot") return []
  if (conversation.state === "CLARIFICATION" && !last.buttons.some((b) => b.payload === REQUEST_HUMAN.payload)) {
    return [...last.buttons, REQUEST_HUMAN]
  }
  return last.buttons
}

const timeFormat = new Intl.DateTimeFormat("fr-FR", {
  hour: "2-digit",
  minute: "2-digit",
  timeZone: "Indian/Antananarivo",
})

export function formatTime(iso: string): string {
  return timeFormat.format(new Date(iso))
}

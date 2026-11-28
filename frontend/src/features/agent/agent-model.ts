// Règles d'affichage de l'espace agent, sans React : faciles à tester.

import type { Speaker } from "@/features/client/conversation-model"
import type { Conversation, ConversationState } from "@/types/conversation"

/** Motifs d'escalade (RM1), tels que le backend les enregistre. */
export const REASON_LABEL: Record<string, string> = {
  request_human: "Demande un conseiller",
  complain: "Réclamation",
  low_confidence: "Assistant sans réponse",
}

export function reasonLabel(reason: string): string {
  return REASON_LABEL[reason] ?? reason
}

/** « à l'instant », « 4 min », « 2 h 05 » : depuis combien de temps une escalade attend. */
export function elapsed(fromIso: string, now: number = Date.now()): string {
  const minutes = Math.max(0, Math.floor((now - new Date(fromIso).getTime()) / 60_000))
  if (minutes < 1) return "à l'instant"
  if (minutes < 60) return `${minutes} min`
  const hours = Math.floor(minutes / 60)
  return `${hours} h ${String(minutes % 60).padStart(2, "0")}`
}

/** Conversations encore suivies par le conseiller, et conversations terminées. */
export function splitConversations(conversations: Conversation[]) {
  return {
    active: conversations.filter((c) => c.state === "EN_COURS_AGENT"),
    ended: conversations.filter((c) => c.state !== "EN_COURS_AGENT").slice(0, 8),
  }
}

const STATE_LABEL: Partial<Record<ConversationState, string>> = {
  EN_ATTENTE_AGENT: "En attente d'un conseiller",
  EN_COURS_AGENT: "Vous répondez",
  RESOLUE: "Clôturée, en attente de l'avis du client",
  FERMEE: "Clôturée",
  ABANDONNEE: "Abandonnée par le client",
}

/**
 * Bandeau côté agent : le client, et où en est la conversation pour ce conseiller.
 * (Le type « agent » du bandeau affiche les initiales de la personne nommée.)
 */
export function clientSpeaker(conversation: Conversation, meId: number | undefined): Speaker {
  let subtitle = STATE_LABEL[conversation.state] ?? "Avec l'assistant"
  if (conversation.state === "EN_COURS_AGENT" && conversation.agent && conversation.agent.id !== meId) {
    subtitle = `Prise en charge par ${conversation.agent.name}`
  }
  return { kind: "agent", title: conversation.client.name, subtitle }
}

/** Le conseiller peut répondre et clôturer seulement la conversation qui lui est affectée. */
export function isMineToAnswer(conversation: Conversation, meId: number | undefined): boolean {
  return conversation.state === "EN_COURS_AGENT" && conversation.agent?.id === meId
}

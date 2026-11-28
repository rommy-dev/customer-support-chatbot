// Libellés de l'historique des conversations, sans React : faciles à tester.

import type { Conversation, ConversationState } from "@/types/conversation"

const STATE_LABEL: Record<ConversationState, string> = {
  NOUVELLE: "En cours",
  EN_COURS_BOT: "En cours",
  CLARIFICATION: "En cours",
  EN_ATTENTE_AGENT: "En attente d'un conseiller",
  EN_COURS_AGENT: "Avec un conseiller",
  RESOLUE: "Terminée",
  FERMEE: "Terminée",
  ABANDONNEE: "Fermée sans suite",
}

export const historyTitle = (conversation: Conversation) => conversation.preview || "Conversation sans question écrite"

const dateFormat = new Intl.DateTimeFormat("fr-FR", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" })

export const historyDate = (iso: string) => dateFormat.format(new Date(iso))

/** « En cours · 28 nov., 15:08 » */
export const historySubtitle = (conversation: Conversation) =>
  `${STATE_LABEL[conversation.state]} · ${historyDate(conversation.started_at)}`

/**
 * Où mène une entrée : la conversation en cours (et celle affichée à l'écran principal)
 * reste sur `/client`, les anciennes s'ouvrent en lecture seule.
 */
export function historyPath(conversation: Conversation, currentId: number | undefined): string {
  if (conversation.is_active || conversation.id === currentId) return "/client"
  return `/client/conversations/${conversation.id}`
}

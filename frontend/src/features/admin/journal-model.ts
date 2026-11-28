// Traduction du journal en français lisible, sans React : facile à tester.

import { reasonLabel } from "@/features/agent/agent-model"
import { ROLE_LABEL } from "@/lib/roles"
import type { ConversationEvent } from "@/types/admin"
import type { Conversation, ConversationState } from "@/types/conversation"

export const STATE_LABEL: Record<ConversationState, string> = {
  NOUVELLE: "Nouvelle",
  EN_COURS_BOT: "Avec l'assistant",
  CLARIFICATION: "Clarification",
  EN_ATTENTE_AGENT: "En attente d'un conseiller",
  EN_COURS_AGENT: "Avec un conseiller",
  RESOLUE: "Résolue",
  FERMEE: "Fermée",
  ABANDONNEE: "Abandonnée",
}

/**
 * États où l'administrateur peut clôturer : ceux où la machine à états accepte
 * `conversation.closed` (backend/app/domain/state_machine.py).
 */
export const ADMIN_CLOSABLE_STATES: ConversationState[] = ["EN_COURS_BOT", "CLARIFICATION", "EN_COURS_AGENT"]

export const canAdminClose = (state: ConversationState) => ADMIN_CLOSABLE_STATES.includes(state)

const EVENT_LABEL: Record<string, string> = {
  "session.started": "Conversation ouverte",
  "message.received": "Message du client",
  "message.sent": "Réponse envoyée",
  "nlu.understood": "Intention comprise",
  "nlu.low_confidence": "Message non compris",
  "escalation.requested": "Escalade demandée",
  "conversation.state_changed": "Changement d'état",
  "conversation.escalated": "Mise en file d'attente",
  "agent.assigned": "Conseiller affecté",
  "conversation.closed": "Conversation clôturée",
  "feedback.submitted": "Avis du client",
  "session.timeout": "Abandon pour inactivité",
}

const CLOSED_BY: Record<string, string> = {
  bot: "à la demande du client (« au revoir »)",
  client: "par le client",
  agent: "par le conseiller",
  admin: "par un administrateur",
}

export function eventLabel(type: string): string {
  return EVENT_LABEL[type] ?? type
}

function stateLabel(state: unknown): string {
  return STATE_LABEL[state as ConversationState] ?? String(state)
}

function percent(value: unknown): string {
  return typeof value === "number" ? `${Math.round(value * 100)} %` : "?"
}

/** Le contenu utile d'un événement, en une phrase (`null` s'il n'ajoute rien au titre). */
export function eventDetail(event: ConversationEvent, conversation?: Conversation): string | null {
  const data = event.payload
  switch (event.type) {
    case "message.received":
    case "message.sent":
      return typeof data.content === "string" ? data.content : null
    case "nlu.understood":
      return `${String(data.intent)} · confiance ${percent(data.confidence)}`
    case "nlu.low_confidence":
      return `${String(data.intent)} · confiance ${percent(data.confidence)} · échec n° ${String(data.fallback_count)}`
    case "escalation.requested":
    case "conversation.escalated":
      return reasonLabel(String(data.reason))
    case "conversation.state_changed":
      return data.from ? `${stateLabel(data.from)} → ${stateLabel(data.to)}` : stateLabel(data.to)
    case "agent.assigned": {
      const agent = conversation?.agent
      const name = agent && agent.id === data.agent_id ? agent.name : `Conseiller n° ${String(data.agent_id)}`
      return `${name} · ${data.mode === "manuel" ? "prise en charge manuelle" : "affectation automatique"}`
    }
    case "conversation.closed":
      return `Clôturée ${CLOSED_BY[String(data.closed_by)] ?? String(data.closed_by)}`
    case "feedback.submitted":
      return `Note : ${String(data.satisfaction)} sur 5`
    case "session.timeout":
      return `${String(data.inactive_minutes)} minutes sans activité`
    default:
      return null
  }
}

/** Auteur affiché : la personne quand on la connaît, sinon son rôle. */
export function actorLabel(event: ConversationEvent): string {
  if (event.actor_role === "system") return "Système"
  const role = ROLE_LABEL[event.actor_role]
  return event.actor ? `${event.actor.name} (${role.toLowerCase()})` : role
}

const dateTimeFormat = new Intl.DateTimeFormat("fr-FR", { dateStyle: "short", timeStyle: "short" })
const preciseTimeFormat = new Intl.DateTimeFormat("fr-FR", { timeStyle: "medium" })
const dayFormat = new Intl.DateTimeFormat("fr-FR", { dateStyle: "long" })

export const formatDateTime = (iso: string) => dateTimeFormat.format(new Date(iso))
/** À la seconde : plusieurs événements se suivent dans la même minute. */
export const formatPreciseTime = (iso: string) => preciseTimeFormat.format(new Date(iso))
export const formatDay = (iso: string) => dayFormat.format(new Date(iso))

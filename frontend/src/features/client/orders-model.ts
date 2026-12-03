// Affichage des commandes du client, sans React : facile à tester.

import { formatPrice } from "@/data/catalog"
import type { ConversationState } from "@/types/conversation"
import type { Order, OrderStatus } from "@/types/order"

import { AGENT_STATES } from "./conversation-model"

export const ORDER_STATUS_LABEL: Record<OrderStatus, string> = {
  en_preparation: "En préparation",
  expediee: "Expédiée",
  livree: "Livrée",
  annulee: "Annulée",
}

/** Phrase comprise par l'assistant (intention ask_order_status, entité order_id). */
export const trackMessage = (orderId: string) => `Où en est ma commande ${orderId} ?`

/**
 * Pourquoi « Suivre » est indisponible (`null` s'il l'est). Avec un conseiller attendu
 * ou présent, la question n'irait pas à l'assistant : c'est au conseiller de répondre.
 */
export function trackBlockedReason(state: ConversationState | undefined): string | null {
  return state && AGENT_STATES.includes(state)
    ? "Un conseiller s'occupe de vous : donnez-lui directement le numéro de commande."
    : null
}

const dayFormat = new Intl.DateTimeFormat("fr-FR", { day: "numeric", month: "short" })

/** « 25 nov. · 152 000 Ar » */
export const orderSummary = (order: Order) =>
  `${dayFormat.format(new Date(order.ordered_at))} · ${formatPrice(Number(order.amount))}`

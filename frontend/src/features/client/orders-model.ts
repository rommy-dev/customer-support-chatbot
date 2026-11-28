// Affichage des commandes du client, sans React : facile à tester.

import { formatPrice } from "@/data/catalog"
import type { Order, OrderStatus } from "@/types/order"

export const ORDER_STATUS_LABEL: Record<OrderStatus, string> = {
  en_preparation: "En préparation",
  expediee: "Expédiée",
  livree: "Livrée",
  annulee: "Annulée",
}

/** Phrase comprise par l'assistant (intention ask_order_status, entité order_id). */
export const trackMessage = (orderId: string) => `Où en est ma commande ${orderId} ?`

const dayFormat = new Intl.DateTimeFormat("fr-FR", { day: "numeric", month: "short" })

/** « 25 nov. · 152 000 Ar » */
export const orderSummary = (order: Order) =>
  `${dayFormat.format(new Date(order.ordered_at))} · ${formatPrice(Number(order.amount))}`

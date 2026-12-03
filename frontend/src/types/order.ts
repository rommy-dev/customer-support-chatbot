// Miroir de OrderRead (app/schemas/order.py).

export type OrderStatus = "en_preparation" | "expediee" | "livree" | "annulee"

export interface Order {
  id: string
  client_id: number
  status: OrderStatus
  /** Ariary ; le backend envoie le décimal en texte. */
  amount: string
  ordered_at: string
  delivered_at: string | null
}

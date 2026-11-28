import type { WsEnvelope } from "@/types/conversation"

/**
 * Adresse absolue du WebSocket. Un chemin (`/ws`, image Docker où nginx fait proxy)
 * est complété avec l'hôte de la page : le même build marche en localhost et depuis
 * un téléphone du réseau local. `ws:` ou `wss:` suit le protocole de la page.
 */
export function resolveWsUrl(
  value: string | undefined,
  page: Pick<Location, "protocol" | "host"> = window.location,
): string {
  const url = value || "ws://localhost:8000/ws"
  if (!url.startsWith("/")) return url
  const scheme = page.protocol === "https:" ? "wss:" : "ws:"
  return `${scheme}//${page.host}${url}`
}

export const WS_URL = resolveWsUrl(import.meta.env.VITE_WS_URL)

export type ConnectionStatus = "connecting" | "open" | "closed"

type EventListener = (event: WsEnvelope) => void
type StatusListener = (status: ConnectionStatus) => void
type WebSocketFactory = (url: string) => WebSocket

const PING_EVERY_MS = 25_000
const MAX_RETRY_DELAY_MS = 15_000

/** Délai avant la n-ième tentative de reconnexion : 1 s, 2 s, 4 s… plafonné à 15 s. */
export function retryDelay(attempt: number): number {
  return Math.min(1000 * 2 ** attempt, MAX_RETRY_DELAY_MS)
}

/**
 * Connexion WebSocket authentifiée au backend (`/ws?token=…`), qui se reconnecte seule.
 *
 * Le serveur renvoie `connection.ready` à chaque connexion : c'est le signal pour
 * relire l'état si des événements ont pu être manqués pendant une coupure.
 */
export class RealtimeClient {
  status: ConnectionStatus = "closed"

  private socket: WebSocket | null = null
  private readonly listeners = new Set<EventListener>()
  private readonly statusListeners = new Set<StatusListener>()
  private attempt = 0
  private retryTimer: ReturnType<typeof setTimeout> | undefined
  private pingTimer: ReturnType<typeof setInterval> | undefined
  private stopped = true

  private readonly url: string
  private readonly token: string
  private readonly createSocket: WebSocketFactory

  constructor(url: string, token: string, createSocket: WebSocketFactory = (target) => new WebSocket(target)) {
    this.url = url
    this.token = token
    this.createSocket = createSocket
  }

  connect(): void {
    if (!this.stopped) return
    this.stopped = false
    this.open()
  }

  close(): void {
    this.stopped = true
    clearTimeout(this.retryTimer)
    clearInterval(this.pingTimer)
    this.socket?.close(1000)
    this.socket = null
    this.setStatus("closed")
  }

  /** Envoie un message si la connexion est ouverte ; renvoie faux sinon. */
  send(message: Omit<WsEnvelope, "ts" | "data"> & { data?: Record<string, unknown> }): boolean {
    if (this.socket?.readyState !== WebSocket.OPEN) return false
    this.socket.send(JSON.stringify(message))
    return true
  }

  subscribe(listener: EventListener): () => void {
    this.listeners.add(listener)
    return () => this.listeners.delete(listener)
  }

  onStatus(listener: StatusListener): () => void {
    this.statusListeners.add(listener)
    return () => this.statusListeners.delete(listener)
  }

  private open(): void {
    this.setStatus("connecting")
    const socket = this.createSocket(`${this.url}?token=${encodeURIComponent(this.token)}`)
    this.socket = socket

    socket.onopen = () => {
      this.attempt = 0
      this.setStatus("open")
      clearInterval(this.pingTimer)
      this.pingTimer = setInterval(() => this.send({ type: "ping", conversation_id: null }), PING_EVERY_MS)
    }
    socket.onmessage = (message: MessageEvent<string>) => {
      let event: WsEnvelope
      try {
        event = JSON.parse(message.data) as WsEnvelope
      } catch {
        return
      }
      if (event.type === "pong") return
      this.listeners.forEach((listener) => listener(event))
    }
    socket.onclose = () => {
      if (this.socket !== socket) return // une connexion plus récente a pris le relais
      clearInterval(this.pingTimer)
      this.socket = null
      this.setStatus("closed")
      if (this.stopped) return
      this.retryTimer = setTimeout(() => this.open(), retryDelay(this.attempt))
      this.attempt += 1
    }
  }

  private setStatus(status: ConnectionStatus): void {
    if (status === this.status) return
    this.status = status
    this.statusListeners.forEach((listener) => listener(status))
  }
}

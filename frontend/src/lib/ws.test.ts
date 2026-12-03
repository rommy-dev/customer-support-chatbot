import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"

import { RealtimeClient, resolveWsUrl, retryDelay } from "@/lib/ws"

/** Faux WebSocket : le test déclenche lui-même ouverture, messages et fermeture. */
class FakeSocket {
  static instances: FakeSocket[] = []
  readyState = 0
  sent: string[] = []
  onopen: (() => void) | null = null
  onmessage: ((event: { data: string }) => void) | null = null
  onclose: (() => void) | null = null
  readonly url: string

  constructor(url: string) {
    this.url = url
    FakeSocket.instances.push(this)
  }

  send(data: string) {
    this.sent.push(data)
  }

  close() {
    this.readyState = 3
    this.onclose?.()
  }

  serverOpen() {
    this.readyState = 1
    this.onopen?.()
  }

  serverSend(message: object) {
    this.onmessage?.({ data: JSON.stringify(message) })
  }

  serverDrop() {
    this.readyState = 3
    this.onclose?.()
  }
}

function makeClient() {
  return new RealtimeClient("ws://test/ws", "jeton é", (url) => new FakeSocket(url) as unknown as WebSocket)
}

beforeEach(() => {
  FakeSocket.instances = []
  vi.useFakeTimers()
})

afterEach(() => vi.useRealTimers())

describe("RealtimeClient", () => {
  it("se connecte avec le jeton encodé dans l'URL et suit l'état", () => {
    const client = makeClient()
    const statuses: string[] = []
    client.onStatus((status) => statuses.push(status))

    client.connect()
    FakeSocket.instances[0].serverOpen()

    expect(FakeSocket.instances[0].url).toBe("ws://test/ws?token=jeton%20%C3%A9")
    expect(statuses).toEqual(["connecting", "open"])
  })

  it("transmet les événements aux abonnés, sauf les pong", () => {
    const client = makeClient()
    const received: string[] = []
    client.subscribe((event) => received.push(event.type))
    client.connect()
    const socket = FakeSocket.instances[0]
    socket.serverOpen()

    socket.serverSend({ type: "pong", conversation_id: null, data: {}, ts: "" })
    socket.serverSend({ type: "message.sent", conversation_id: 1, data: {}, ts: "" })
    socket.onmessage?.({ data: "pas du json" })

    expect(received).toEqual(["message.sent"])
  })

  it("n'envoie que si la connexion est ouverte", () => {
    const client = makeClient()
    client.connect()
    const socket = FakeSocket.instances[0]

    expect(client.send({ type: "typing.start", conversation_id: 1 })).toBe(false)
    socket.serverOpen()
    expect(client.send({ type: "typing.start", conversation_id: 1 })).toBe(true)
    expect(JSON.parse(socket.sent[0])).toEqual({ type: "typing.start", conversation_id: 1 })
  })

  it("se reconnecte après une coupure, avec un délai croissant", () => {
    const client = makeClient()
    client.connect()
    FakeSocket.instances[0].serverDrop()
    expect(client.status).toBe("closed")

    vi.advanceTimersByTime(retryDelay(0))
    expect(FakeSocket.instances).toHaveLength(2)

    FakeSocket.instances[1].serverDrop()
    vi.advanceTimersByTime(retryDelay(0))
    expect(FakeSocket.instances).toHaveLength(2) // 2e tentative : 2 s
    vi.advanceTimersByTime(retryDelay(1) - retryDelay(0))
    expect(FakeSocket.instances).toHaveLength(3)
  })

  it("ne se reconnecte plus après close()", () => {
    const client = makeClient()
    client.connect()
    FakeSocket.instances[0].serverOpen()
    client.close()

    vi.advanceTimersByTime(60_000)
    expect(FakeSocket.instances).toHaveLength(1)
    expect(client.status).toBe("closed")
  })

  it("envoie un ping régulier pour garder la connexion", () => {
    const client = makeClient()
    client.connect()
    const socket = FakeSocket.instances[0]
    socket.serverOpen()

    vi.advanceTimersByTime(25_000)
    expect(socket.sent.map((data) => JSON.parse(data).type)).toEqual(["ping"])
  })
})

describe("retryDelay", () => {
  it("double à chaque tentative et plafonne à 15 s", () => {
    expect([0, 1, 2, 3, 4, 10].map(retryDelay)).toEqual([1000, 2000, 4000, 8000, 15000, 15000])
  })
})

describe("resolveWsUrl", () => {
  const http = { protocol: "http:", host: "192.168.1.20:5173" }

  it("garde une adresse absolue telle quelle", () => {
    expect(resolveWsUrl("ws://localhost:8000/ws", http)).toBe("ws://localhost:8000/ws")
  })

  it("complète un chemin avec l'hôte de la page", () => {
    expect(resolveWsUrl("/ws", http)).toBe("ws://192.168.1.20:5173/ws")
  })

  it("passe en wss quand la page est en https", () => {
    expect(resolveWsUrl("/ws", { protocol: "https:", host: "demo.test" })).toBe("wss://demo.test/ws")
  })

  it("prend l'adresse locale par défaut sans variable", () => {
    expect(resolveWsUrl(undefined, http)).toBe("ws://localhost:8000/ws")
  })
})

import { useCallback, useEffect, useMemo, useSyncExternalStore } from "react"

import { type ConnectionStatus, RealtimeClient, WS_URL } from "@/lib/ws"
import { useAuthStore } from "@/stores/auth-store"
import type { WsEnvelope } from "@/types/conversation"

// Une seule connexion par jeton, partagée par tous les composants qui l'utilisent ;
// fermée quand le dernier composant qui s'en sert disparaît.
const shared = new Map<string, { client: RealtimeClient; users: number }>()

function clientFor(token: string): RealtimeClient {
  let entry = shared.get(token)
  if (!entry) {
    entry = { client: new RealtimeClient(WS_URL, token), users: 0 }
    shared.set(token, entry)
  }
  return entry.client
}

function retain(token: string, client: RealtimeClient): void {
  // Après un démontage (StrictMode, navigation), le même client est rouvert.
  let entry = shared.get(token)
  if (!entry) {
    entry = { client, users: 0 }
    shared.set(token, entry)
  }
  entry.users += 1
  entry.client.connect()
}

function release(token: string): void {
  const entry = shared.get(token)
  if (!entry) return
  entry.users -= 1
  if (entry.users <= 0) {
    entry.client.close()
    shared.delete(token)
  }
}

const noop = () => {}

/**
 * Connexion temps réel de l'utilisateur connecté.
 *
 * `onEvent` reçoit chaque enveloppe du serveur ; `send` renvoie faux si la connexion
 * est coupée (l'appelant peut alors passer par l'API REST).
 */
export function useWebSocket(onEvent?: (event: WsEnvelope) => void) {
  const token = useAuthStore((state) => state.token)
  const client = useMemo(() => (token ? clientFor(token) : null), [token])

  useEffect(() => {
    if (!token || !client) return
    retain(token, client)
    return () => release(token)
  }, [token, client])

  useEffect(() => {
    if (!client || !onEvent) return
    return client.subscribe(onEvent)
  }, [client, onEvent])

  const status = useSyncExternalStore<ConnectionStatus>(
    useCallback((notify) => (client ? client.onStatus(notify) : noop), [client]),
    () => client?.status ?? "closed",
  )

  const send = useCallback<RealtimeClient["send"]>(
    (message) => client?.send(message) ?? false,
    [client],
  )

  return { status, send }
}

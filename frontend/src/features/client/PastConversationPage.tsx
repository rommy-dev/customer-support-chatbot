import { useQuery } from "@tanstack/react-query"
import { ArrowLeftIcon, LockIcon, RotateCwIcon } from "lucide-react"
import { Link, Navigate, useParams } from "react-router"

import { ChatWindow } from "@/components/chat/ChatWindow"
import { Button } from "@/components/ui/button"
import { getApiErrorMessage } from "@/lib/api"
import { conversationApi } from "@/lib/conversation-api"

import { ClientNavDrawer } from "./ClientNav"
import { historyDate, historyPath } from "./history-model"
import { clientConversationQuery } from "./use-client-conversation"

/** Ancienne conversation : on la relit, on ne peut plus y écrire. */
export default function PastConversationPage() {
  const id = Number(useParams().conversationId)
  const { data: current } = useQuery(clientConversationQuery)
  const past = useQuery({
    queryKey: ["client-past-conversation", id],
    queryFn: () => conversationApi.get(id),
    staleTime: 0,
  })
  const conversation = past.data

  // Celle qui se poursuit (ou affichée à l'écran principal) se lit et s'écrit sur /client.
  if (conversation && historyPath(conversation, current?.id) === "/client") return <Navigate to="/client" replace />

  return (
    <>
      <div className="border-b border-ink-border">
        <div className="mx-auto flex max-w-[44rem] items-center gap-3 px-4 py-3 sm:px-6">
          <Link
            to="/client"
            aria-label="Retour à la conversation en cours"
            className="flex size-10 shrink-0 items-center justify-center rounded-full border border-ink-border hover:bg-ink-foreground/10"
          >
            <ArrowLeftIcon className="size-4.5" aria-hidden />
          </Link>
          <div className="min-w-0 flex-1">
            <h1 className="truncate text-base font-semibold">Ancienne conversation</h1>
            <p className="truncate text-xs text-ink-muted">
              {conversation ? historyDate(conversation.started_at) : "Chargement…"}
            </p>
          </div>
          <ClientNavDrawer />
        </div>
      </div>

      {past.isError ? (
        <div className="mx-auto flex max-w-md flex-1 flex-col items-center justify-center gap-4 px-6 text-center">
          <p className="text-sm text-ink-muted">{getApiErrorMessage(past.error)}</p>
          <Button variant="inverse" size="xl" onClick={() => void past.refetch()}>
            <RotateCwIcon aria-hidden />
            Réessayer
          </Button>
        </div>
      ) : !conversation ? (
        <p className="flex-1 p-6 text-center text-sm text-ink-muted" aria-busy>
          Chargement de la conversation…
        </p>
      ) : (
        <ChatWindow
          key={conversation.id}
          conversation={conversation}
          pendingText={null}
          botThinking={false}
          agentTyping={false}
        />
      )}

      <div className="border-t border-ink-border">
        <div className="mx-auto flex max-w-[44rem] flex-col gap-3 px-4 py-3 sm:flex-row sm:items-center sm:justify-between sm:px-6">
          <p className="flex items-center gap-2 text-sm text-ink-muted">
            <LockIcon className="size-4 shrink-0" aria-hidden />
            Lecture seule : cette conversation ne peut pas être reprise.
          </p>
          <Button variant="inverse" size="xl" render={<Link to="/client" />} nativeButton={false} className="shrink-0">
            Revenir à l'assistant
          </Button>
        </div>
      </div>
    </>
  )
}

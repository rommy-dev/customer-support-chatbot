import { ArrowLeftIcon } from "lucide-react"
import { useState } from "react"
import { Link, useParams } from "react-router"

import { ConfirmDialog } from "@/components/chat/ConfirmDialog"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { getApiErrorMessage } from "@/lib/api"

import {
  actorLabel,
  canAdminClose,
  eventDetail,
  eventLabel,
  formatDateTime,
  formatDay,
  formatPreciseTime,
  STATE_LABEL,
} from "./journal-model"
import { useCloseConversation, useConversationJournal } from "./use-journal"

function Fact({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex flex-col">
      <dt className="text-xs text-ink-muted">{label}</dt>
      <dd className="font-medium tabular-nums">{value}</dd>
    </div>
  )
}

/** Chronologie d'une conversation : qui a fait quoi, et quand (RM5). */
export default function JournalDetailPage() {
  const id = Number(useParams().conversationId)
  const { conversation, events } = useConversationJournal(id)
  const close = useCloseConversation()
  const [confirming, setConfirming] = useState(false)
  const info = conversation.data
  const error = conversation.error ?? events.error

  return (
    <div className="flex flex-col gap-6">
      <Link to="/admin/journal" className="flex w-fit items-center gap-1.5 text-sm text-ink-muted hover:text-ink-foreground">
        <ArrowLeftIcon className="size-4" aria-hidden />
        Journal
      </Link>

      {error ? (
        <div className="flex flex-col items-start gap-3">
          <p role="alert">{getApiErrorMessage(error)}</p>
          <Button
            variant="ink-outline"
            onClick={() => {
              void conversation.refetch()
              void events.refetch()
            }}
          >
            Réessayer
          </Button>
        </div>
      ) : !info || !events.data ? (
        <p className="text-ink-muted" aria-busy>
          Chargement de la conversation…
        </p>
      ) : (
        <>
          <div className="flex flex-col gap-4">
            <div className="flex flex-wrap items-center gap-3">
              <h1 className="text-[1.875rem] leading-tight font-semibold tracking-[-0.02em]">
                Conversation #{info.id}
              </h1>
              <Badge variant="outline" className="border-ink-border">{STATE_LABEL[info.state]}</Badge>
              {canAdminClose(info.state) && (
                <>
                  <Button
                    variant="ink-outline"
                    className="ml-auto"
                    disabled={close.isPending}
                    onClick={() => setConfirming(true)}
                  >
                    Clôturer
                  </Button>
                  <ConfirmDialog
                    open={confirming}
                    onOpenChange={setConfirming}
                    title={`Clôturer la conversation #${info.id} ?`}
                    description="Elle passe à « Résolue » : le client ne peut plus y écrire et il est invité à la noter. L'action est journalisée à votre nom."
                    confirmLabel="Clôturer"
                    pending={close.isPending}
                    onConfirm={() => close.mutate(info.id)}
                  />
                </>
              )}
            </div>
            <dl className="grid grid-cols-2 gap-4 sm:grid-cols-5">
              <Fact label="Client" value={info.client.name} />
              <Fact label="Conseiller" value={info.agent?.name ?? "Aucun"} />
              <Fact label="Ouverte le" value={formatDateTime(info.started_at)} />
              <Fact label="Terminée le" value={info.ended_at ? formatDateTime(info.ended_at) : "En cours"} />
              <Fact label="Avis du client" value={info.satisfaction ? `${info.satisfaction} sur 5` : "Aucun"} />
            </dl>
          </div>

          {events.data.length === 0 ? (
            <p className="rounded-xl border border-dashed border-ink-border px-4 py-8 text-center text-ink-muted">
              Aucun événement enregistré.
            </p>
          ) : (
            <ol aria-label="Chronologie des événements" className="divide-y divide-ink-border overflow-hidden rounded-xl border border-ink-border bg-ink-raised">
              {events.data.map((event, index) => {
                const detail = eventDetail(event, info)
                const day = formatDay(event.created_at)
                const newDay = index === 0 || day !== formatDay(events.data[index - 1].created_at)
                return (
                  <li key={event.id}>
                    {newDay && <p className="border-b border-ink-border bg-ink-foreground/8 px-4 py-1.5 text-xs font-medium">{day}</p>}
                    <div className="flex gap-4 px-4 py-3">
                      <time dateTime={event.created_at} className="w-16 shrink-0 text-sm text-ink-muted tabular-nums">
                        {formatPreciseTime(event.created_at)}
                      </time>
                      <div className="flex min-w-0 flex-1 flex-col gap-0.5">
                        <p className="flex flex-wrap items-baseline justify-between gap-x-3">
                          <span className="font-medium">{eventLabel(event.type)}</span>
                          <span className="text-xs text-ink-muted">{actorLabel(event)}</span>
                        </p>
                        {detail && <p className="text-sm break-words whitespace-pre-line text-ink-muted">{detail}</p>}
                        <code className="text-xs text-ink-muted">{event.type}</code>
                      </div>
                    </div>
                  </li>
                )
              })}
            </ol>
          )}
        </>
      )}
    </div>
  )
}

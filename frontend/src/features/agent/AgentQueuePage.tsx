import { HeadsetIcon } from "lucide-react"
import { Link } from "react-router"

import { Button } from "@/components/ui/button"

import { AgentNavDrawer } from "./AgentNav"
import { reasonLabel } from "./agent-model"
import { useAvailability, useMyConversations, useQueue } from "./use-agent"

/**
 * Accueil de l'espace agent (aucune conversation ouverte) : dit quoi faire maintenant,
 * selon la file d'attente et la disponibilité du conseiller.
 */
export default function AgentQueuePage() {
  const queue = useQueue()
  const mine = useMyConversations()
  const { isAvailable, setAvailable, pending } = useAvailability()
  const waiting = queue.data ?? []
  const active = (mine.data ?? []).filter((conversation) => conversation.state === "EN_COURS_AGENT")
  const next = waiting[0]

  return (
    <>
      <h1 className="sr-only">Espace agent</h1>
      <div className="flex items-center justify-between gap-3 border-b border-ink-border px-4 py-3 md:hidden">
        <p className="font-semibold">Service client</p>
        <AgentNavDrawer />
      </div>
      <div className="mx-auto flex w-full max-w-[44rem] flex-1 flex-col justify-center gap-8 px-6 py-12">
        <span className="flex size-12 items-center justify-center rounded-full border border-ink-border" aria-hidden>
          <HeadsetIcon className="size-5" />
        </span>
        <div className="flex flex-col gap-3">
          <p className="text-[1.875rem] leading-tight font-semibold tracking-[-0.02em] text-balance">
            {waiting.length > 0
              ? `${waiting.length} client${waiting.length > 1 ? "s" : ""} attend${waiting.length > 1 ? "ent" : ""} un conseiller`
              : "Aucun client en attente"}
          </p>
          <p className="max-w-[34rem] leading-relaxed text-ink-muted">
            {waiting.length > 0
              ? "Ouvrez une demande de la file pour lire l'échange avec l'assistant, puis prenez-la en charge."
              : active.length > 0
                ? `Vous suivez ${active.length} conversation${active.length > 1 ? "s" : ""}. Les nouvelles escalades arriveront dans la file, à gauche.`
                : "Les nouvelles escalades arrivent dans la file, à gauche, en direct."}
          </p>
        </div>

        <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
          {next ? (
            <Button variant="inverse" size="xl" render={<Link to={`/agent/conversations/${next.conversation.id}`} />} nativeButton={false}>
              Ouvrir la demande de {next.conversation.client.name}
              <span className="sr-only"> ({reasonLabel(next.reason)})</span>
            </Button>
          ) : (
            !isAvailable && (
              <Button variant="inverse" size="xl" onClick={() => setAvailable(true)} disabled={pending}>
                Me rendre disponible
              </Button>
            )
          )}
        </div>
        {!isAvailable && (
          <p className="text-sm text-ink-muted">
            Vous êtes indisponible : aucune escalade ne vous est affectée automatiquement.
          </p>
        )}
      </div>
    </>
  )
}

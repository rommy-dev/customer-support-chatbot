import { ChevronDownIcon, ChevronRightIcon } from "lucide-react"
import { Link, useSearchParams } from "react-router"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { getApiErrorMessage } from "@/lib/api"
import type { ConversationState } from "@/types/conversation"

import { formatDateTime, STATE_LABEL } from "./journal-model"
import { PAGE_SIZE, useJournal } from "./use-journal"

const ALL = "all"

/** Filtre par état (menu déroulant shadcn). */
function StateFilter({ state, onChange }: { state?: ConversationState; onChange: (state?: string) => void }) {
  const current = state ? STATE_LABEL[state] : "Tous les états"
  return (
    <DropdownMenu>
      <DropdownMenuTrigger
        aria-label={`Filtrer par état : ${current}`}
        render={<Button variant="ink-outline" size="lg" className="w-full justify-between sm:w-64" />}
      >
        {current}
        <ChevronDownIcon aria-hidden />
      </DropdownMenuTrigger>
      {/* Rendu hors de l'espace admin (portail) : il reprend le thème sombre. */}
      <DropdownMenuContent align="end" className="dark">
        <DropdownMenuRadioGroup
          value={state ?? ALL}
          onValueChange={(value) => onChange(value === ALL ? undefined : String(value))}
        >
          <DropdownMenuRadioItem value={ALL} closeOnClick>
            Tous les états
          </DropdownMenuRadioItem>
          {Object.entries(STATE_LABEL).map(([value, label]) => (
            <DropdownMenuRadioItem key={value} value={value} closeOnClick>
              {label}
            </DropdownMenuRadioItem>
          ))}
        </DropdownMenuRadioGroup>
      </DropdownMenuContent>
    </DropdownMenu>
  )
}

/** Liste des conversations. Le filtre et la page sont dans l'URL : « retour » les retrouve. */
export default function JournalPage() {
  const [params, setParams] = useSearchParams()
  const raw = params.get("state")
  const state = raw && raw in STATE_LABEL ? (raw as ConversationState) : undefined
  const page = Math.max(0, Number(params.get("page")) || 0)
  const journal = useJournal(state, page)
  const rows = (journal.data ?? []).slice(0, PAGE_SIZE)
  const hasNext = (journal.data?.length ?? 0) > PAGE_SIZE

  const show = (nextState: string | undefined, nextPage: number) => {
    const next = new URLSearchParams()
    if (nextState) next.set("state", nextState)
    if (nextPage > 0) next.set("page", String(nextPage))
    setParams(next, { replace: true })
  }

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div className="flex flex-col gap-1">
          <h1 className="text-[1.875rem] leading-tight font-semibold tracking-[-0.02em]">Journal des conversations</h1>
          <p className="text-ink-muted">Chaque conversation et la chronologie de ses événements, en direct.</p>
        </div>
        <StateFilter state={state} onChange={(next) => show(next, 0)} />
      </div>

      {journal.isError ? (
        <div className="flex flex-col items-start gap-3">
          <p role="alert">{getApiErrorMessage(journal.error)}</p>
          <Button variant="ink-outline" onClick={() => void journal.refetch()}>
            Réessayer
          </Button>
        </div>
      ) : journal.isPending ? (
        <p className="text-ink-muted" aria-busy>
          Chargement du journal…
        </p>
      ) : rows.length === 0 ? (
        <p className="rounded-xl border border-dashed border-ink-border px-4 py-8 text-center text-ink-muted">
          {state ? "Aucune conversation dans cet état." : "Aucune conversation pour l'instant."}
        </p>
      ) : (
        <ul className="divide-y divide-ink-border overflow-hidden rounded-xl border border-ink-border bg-ink-raised">
          {rows.map((conversation) => (
            <li key={conversation.id}>
              <Link
                to={`/admin/journal/${conversation.id}`}
                className="flex items-center gap-4 px-4 py-3 transition-colors hover:bg-ink-foreground/8"
              >
                <span className="w-12 shrink-0 text-sm text-ink-muted tabular-nums">#{conversation.id}</span>
                <span className="flex min-w-0 flex-1 flex-col">
                  <span className="truncate font-medium">{conversation.client.name}</span>
                  <span className="truncate text-sm text-ink-muted">
                    {conversation.agent ? `Suivie par ${conversation.agent.name}` : "Sans conseiller"}
                  </span>
                </span>
                <span className="flex shrink-0 flex-col items-end gap-1 sm:flex-row sm:items-center sm:gap-4">
                  <Badge variant="outline" className="border-ink-border">{STATE_LABEL[conversation.state]}</Badge>
                  <span className="text-xs text-ink-muted tabular-nums sm:w-32 sm:text-right">
                    <span className="sr-only">Dernière activité : </span>
                    {formatDateTime(conversation.last_activity_at)}
                  </span>
                </span>
                <ChevronRightIcon className="hidden size-4 shrink-0 text-ink-muted sm:block" aria-hidden />
              </Link>
            </li>
          ))}
        </ul>
      )}

      {(page > 0 || hasNext) && (
        <nav aria-label="Pages du journal" className="flex items-center justify-between gap-3">
          <Button variant="ink-outline" disabled={page === 0} onClick={() => show(state, page - 1)}>
            Plus récentes
          </Button>
          <span className="text-sm text-ink-muted tabular-nums">Page {page + 1}</span>
          <Button variant="ink-outline" disabled={!hasNext} onClick={() => show(state, page + 1)}>
            Plus anciennes
          </Button>
        </nav>
      )}
    </div>
  )
}

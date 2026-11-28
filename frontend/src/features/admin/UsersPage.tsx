import { ChevronDownIcon, RefreshCwIcon, SearchIcon } from "lucide-react"
import { useState } from "react"

import { ConfirmDialog } from "@/components/chat/ConfirmDialog"
import { Button } from "@/components/ui/button"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { Input } from "@/components/ui/input"
import { useDebouncedValue } from "@/hooks/use-debounced-value"
import { getApiErrorMessage } from "@/lib/api"
import { useAuthStore } from "@/stores/auth-store"
import type { User, UserRole } from "@/types/user"

import { NewAccountDialog } from "./UserForm"
import { useSetAgentAvailability, useSetUserActive, useUsers } from "./use-users"
import { UsersTable } from "./UsersTable"

const timeFormat = new Intl.DateTimeFormat("fr-FR", { timeStyle: "medium" })

const ALL = "all"
const FILTERS: Record<UserRole | typeof ALL, string> = {
  all: "Tous les rôles",
  client: "Clients",
  agent: "Agents",
  admin: "Administrateurs",
}
type Filter = keyof typeof FILTERS

function RoleFilter({ value, onChange }: { value: Filter; onChange: (value: Filter) => void }) {
  return (
    <DropdownMenu>
      <DropdownMenuTrigger
        aria-label={`Filtrer par rôle : ${FILTERS[value]}`}
        render={<Button variant="ink-outline" size="lg" className="w-full justify-between sm:w-52" />}
      >
        {FILTERS[value]}
        <ChevronDownIcon aria-hidden />
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="dark">
        <DropdownMenuRadioGroup value={value} onValueChange={(next) => onChange(next as Filter)}>
          {Object.entries(FILTERS).map(([key, label]) => (
            <DropdownMenuRadioItem key={key} value={key} closeOnClick>
              {label}
            </DropdownMenuRadioItem>
          ))}
        </DropdownMenuRadioGroup>
      </DropdownMenuContent>
    </DropdownMenu>
  )
}

/** Comptes de la boutique : liste, création du personnel, désactivation et réactivation. */
export default function UsersPage() {
  const me = useAuthStore((state) => state.user)
  const users = useUsers()
  const setActive = useSetUserActive()
  const setAvailability = useSetAgentAvailability()
  const [filter, setFilter] = useState<Filter>(ALL)
  const [toDeactivate, setToDeactivate] = useState<User | null>(null)
  const [search, setSearch] = useState("")
  const email = useDebouncedValue(search.trim(), 300)

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div className="flex flex-col gap-1">
          <h1 className="text-[1.875rem] leading-tight font-semibold tracking-[-0.02em]">Utilisateurs</h1>
          <p className="text-ink-muted">Les clients s'inscrivent seuls ; vous créez les conseillers et les admins.</p>
        </div>
        <NewAccountDialog />
      </div>

      <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
        <div className="relative sm:w-80">
          <SearchIcon className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-ink-muted" aria-hidden />
          <Input
            type="search"
            aria-label="Rechercher par email"
            placeholder="Rechercher par email…"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            className="h-9 pl-9"
          />
        </div>
        <RoleFilter value={filter} onChange={setFilter} />
        <p className="flex items-center gap-2 text-xs text-ink-muted sm:ml-auto">
          <RefreshCwIcon className={users.isFetching ? "size-3.5 animate-spin" : "size-3.5"} aria-hidden />
          {users.isError && users.data
            ? "Actualisation impossible, nouvel essai en cours"
            : users.dataUpdatedAt
              ? `Actualisé à ${timeFormat.format(users.dataUpdatedAt)}`
              : "Actualisation automatique"}
        </p>
      </div>

      {users.isError && !users.data ? (
        <div className="flex flex-col items-start gap-3">
          <p role="alert">{getApiErrorMessage(users.error)}</p>
          <Button variant="ink-outline" onClick={() => void users.refetch()}>
            Réessayer
          </Button>
        </div>
      ) : users.isPending ? (
        <p className="text-ink-muted" aria-busy>
          Chargement des comptes…
        </p>
      ) : (
        <UsersTable
          key={`${filter}:${email}`}
          users={users.data}
          filters={{ role: filter, email }}
          meId={me?.id}
          busy={setActive.isPending || setAvailability.isPending}
          onToggleAccount={(user) => (user.is_active ? setToDeactivate(user) : setActive.mutate({ user, isActive: true }))}
          onToggleAvailability={(user) => setAvailability.mutate({ user, isAvailable: !user.is_available })}
        />
      )}

      <ConfirmDialog
        open={toDeactivate !== null}
        onOpenChange={(open) => !open && setToDeactivate(null)}
        title="Désactiver ce compte ?"
        description={`${toDeactivate?.name ?? ""} ne pourra plus se connecter. Son historique est conservé et vous pourrez réactiver le compte.`}
        confirmLabel="Désactiver le compte"
        onConfirm={() => toDeactivate && setActive.mutate({ user: toDeactivate, isActive: false })}
      />
    </div>
  )
}

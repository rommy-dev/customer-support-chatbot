// « Data Table » shadcn : composant Table + TanStack Table (filtres et pages côté navigateur).

import {
  type ColumnDef,
  flexRender,
  getCoreRowModel,
  getFilteredRowModel,
  getPaginationRowModel,
  type PaginationState,
  useReactTable,
} from "@tanstack/react-table"
import { useState } from "react"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { ROLE_LABEL } from "@/lib/roles"
import type { AdminUser } from "@/types/admin"
import type { UserRole } from "@/types/user"

const PAGE_SIZE = 10
const dateFormat = new Intl.DateTimeFormat("fr-FR", { dateStyle: "medium" })
const NO_USERS: AdminUser[] = []

export interface UserFilters {
  role: UserRole | "all"
  email: string
}

interface Actions {
  busy: boolean
  /** Agit sur le compte : un compte désactivé ne peut plus se connecter. */
  onToggleAccount: (user: AdminUser) => void
  /** Agit sur l'affectation des escalades à un conseiller (RM2), pas sur son compte. */
  onToggleAvailability: (user: AdminUser) => void
}

function columns({ meId, busy, onToggleAccount, onToggleAvailability }: Actions & { meId?: number }): ColumnDef<AdminUser>[] {
  return [
    {
      accessorKey: "name",
      header: "Nom",
      cell: ({ row }) => <span className="font-medium">{row.original.name}</span>,
    },
    { accessorKey: "email", header: "Email", filterFn: "includesString" },
    {
      accessorKey: "role",
      header: "Rôle",
      filterFn: "equalsString",
      cell: ({ row }) => (
        <Badge variant="outline" className="border-ink-border">
          {ROLE_LABEL[row.original.role]}
        </Badge>
      ),
    },
    {
      accessorKey: "created_at",
      header: "Créé le",
      cell: ({ row }) => <span className="tabular-nums">{dateFormat.format(new Date(row.original.created_at))}</span>,
    },
    {
      accessorKey: "is_available",
      header: "Disponibilité (conseillers)",
      cell: ({ row }) => {
        const user = row.original
        if (user.role !== "agent") return <span className="text-ink-muted">—</span>
        // Un compte désactivé ne reçoit rien : sa disponibilité ne se règle pas.
        if (!user.is_active) return <span className="text-ink-muted">Compte désactivé</span>
        const action = user.is_available ? "Rendre indisponible" : "Rendre disponible"
        return (
          <div className="flex items-center justify-between gap-3">
            <span className="flex items-center gap-2">
              <span
                className={user.is_available ? "size-2 rounded-full bg-success" : "size-2 rounded-full border border-ink-muted"}
                aria-hidden
              />
              {user.is_available ? "Disponible" : "Indisponible"}
            </span>
            <Button
              variant="ink-outline"
              size="sm"
              disabled={busy}
              aria-label={`${action} : ${user.name}`}
              onClick={() => onToggleAvailability(user)}
            >
              {action}
            </Button>
          </div>
        )
      },
    },
    {
      accessorKey: "is_active",
      header: "Compte",
      cell: ({ row }) =>
        row.original.is_active ? <span>Actif</span> : <Badge variant="destructive">Désactivé</Badge>,
    },
    {
      id: "account-action",
      header: "Action sur le compte",
      cell: ({ row }) => {
        const user = row.original
        if (user.id === meId) return <span className="text-ink-muted">Votre compte</span>
        const action = user.is_active ? "Désactiver le compte" : "Réactiver le compte"
        const blocked = user.is_active ? user.deactivation_blocked : null
        return (
          <div className="flex flex-col items-start gap-1">
            <Button
              variant={user.is_active ? "destructive" : "inverse"}
              size="sm"
              disabled={busy || blocked !== null}
              aria-label={`${action} de ${user.name}`}
              onClick={() => onToggleAccount(user)}
            >
              {action}
            </Button>
            {blocked && <span className="text-xs text-ink-muted">{blocked}</span>}
          </div>
        )
      },
    },
  ]
}

/** À remonter (`key`) quand les filtres changent : on revient alors à la première page. */
export function UsersTable({
  users = NO_USERS,
  filters,
  meId,
  ...actions
}: Actions & {
  users?: AdminUser[]
  filters: UserFilters
  meId?: number
}) {
  const [pagination, setPagination] = useState<PaginationState>({ pageIndex: 0, pageSize: PAGE_SIZE })
  const columnFilters = [
    ...(filters.role === "all" ? [] : [{ id: "role", value: filters.role }]),
    ...(filters.email ? [{ id: "email", value: filters.email }] : []),
  ]
  // Avertissement attendu avec TanStack Table : le React Compiler ne mémoïse pas ce composant.
  // eslint-disable-next-line react-hooks/incompatible-library
  const table = useReactTable({
    data: users,
    columns: columns({ meId, ...actions }),
    state: { columnFilters, pagination },
    onPaginationChange: setPagination,
    // Le rafraîchissement automatique ne doit pas ramener à la première page.
    autoResetPageIndex: false,
    getCoreRowModel: getCoreRowModel(),
    getFilteredRowModel: getFilteredRowModel(),
    getPaginationRowModel: getPaginationRowModel(),
  })
  const total = table.getFilteredRowModel().rows.length
  const pages = Math.max(1, table.getPageCount())

  // Des comptes ont disparu du filtre (désactivation…) : on ne reste pas sur une page vide.
  if (pagination.pageIndex >= pages) setPagination((current) => ({ ...current, pageIndex: pages - 1 }))

  return (
    <div className="flex flex-col gap-3">
      <div className="overflow-hidden rounded-xl border border-ink-border bg-ink-raised">
        <Table>
          <TableHeader>
            {table.getHeaderGroups().map((group) => (
              <TableRow key={group.id} className="border-ink-border hover:bg-transparent">
                {group.headers.map((header) => (
                  <TableHead key={header.id} className="px-4 text-xs text-ink-muted">
                    {flexRender(header.column.columnDef.header, header.getContext())}
                  </TableHead>
                ))}
              </TableRow>
            ))}
          </TableHeader>
          <TableBody>
            {table.getRowModel().rows.length === 0 ? (
              <TableRow className="hover:bg-transparent">
                <TableCell colSpan={table.getAllColumns().length} className="h-24 text-center text-ink-muted">
                  Aucun compte ne correspond à ces filtres.
                </TableCell>
              </TableRow>
            ) : (
              table.getRowModel().rows.map((row) => (
                <TableRow key={row.original.id} className="border-ink-border">
                  {row.getVisibleCells().map((cell) => (
                    <TableCell key={cell.id} className="px-4 py-3">
                      {flexRender(cell.column.columnDef.cell, cell.getContext())}
                    </TableCell>
                  ))}
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </div>

      <nav aria-label="Pages des comptes" className="flex flex-wrap items-center justify-between gap-3">
        <p className="text-sm text-ink-muted tabular-nums" aria-live="polite">
          {total} compte{total > 1 ? "s" : ""} · page {Math.min(pagination.pageIndex + 1, pages)} sur {pages}
        </p>
        <div className="flex gap-2">
          <Button variant="ink-outline" size="sm" disabled={!table.getCanPreviousPage()} onClick={() => table.previousPage()}>
            Précédent
          </Button>
          <Button variant="ink-outline" size="sm" disabled={!table.getCanNextPage()} onClick={() => table.nextPage()}>
            Suivant
          </Button>
        </div>
      </nav>
    </div>
  )
}

import { useQuery } from "@tanstack/react-query"
import { PackageIcon } from "lucide-react"
import { useNavigate } from "react-router"

import { Button } from "@/components/ui/button"
import { SidebarGroup, SidebarGroupContent, SidebarGroupLabel } from "@/components/ui/sidebar"

import { ORDER_STATUS_LABEL, orderSummary, trackBlockedReason } from "./orders-model"
import { clientConversationQuery } from "./use-client-conversation"
import { useOrders, useTrackOrder } from "./use-orders"

const BOX = "mx-2 rounded-md border border-dashed border-sidebar-border px-3 py-3 text-xs leading-relaxed text-sidebar-foreground/70"

/** Section « Mes commandes » du menu client : le numéro est là, plus besoin de le chercher. */
export function OrderList({ onNavigate }: { onNavigate?: () => void }) {
  const orders = useOrders()
  const track = useTrackOrder()
  const navigate = useNavigate()
  const { data: conversation } = useQuery(clientConversationQuery)
  const blockedReason = trackBlockedReason(conversation?.state)

  return (
    <SidebarGroup>
      <SidebarGroupLabel>
        <PackageIcon aria-hidden />
        <span className="ml-2">Mes commandes</span>
      </SidebarGroupLabel>
      <SidebarGroupContent>
        {orders.isPending ? (
          <p className="px-2 py-1 text-xs text-sidebar-foreground/70">Chargement…</p>
        ) : orders.isError ? (
          <div className={BOX}>
            <p role="alert">Impossible de charger vos commandes.</p>
            <button type="button" className="mt-1 underline underline-offset-4" onClick={() => void orders.refetch()}>
              Réessayer
            </button>
          </div>
        ) : orders.data.length === 0 ? (
          <p className={BOX}>Vous n'avez pas encore de commande.</p>
        ) : (
          <>
            {blockedReason && (
              <p id="track-blocked-hint" className="px-2 pb-1.5 text-xs leading-relaxed text-sidebar-foreground/70">
                {blockedReason}
              </p>
            )}
            <ul className="flex flex-col gap-1.5 px-2">
              {orders.data.map((order) => (
                <li key={order.id} className="flex items-center gap-2 rounded-md border border-sidebar-border px-3 py-2">
                  <div className="min-w-0 flex-1">
                    <p className="text-sm font-medium tabular-nums">{order.id}</p>
                    <p className="text-xs text-sidebar-foreground/80">{ORDER_STATUS_LABEL[order.status]}</p>
                    <p className="truncate text-xs text-sidebar-foreground/60 tabular-nums">{orderSummary(order)}</p>
                  </div>
                  <Button
                    variant="ink-outline"
                    size="sm"
                    disabled={track.isPending || blockedReason !== null}
                    aria-label={`Suivre la commande ${order.id}`}
                    aria-describedby={blockedReason ? "track-blocked-hint" : undefined}
                    onClick={() => {
                      track.mutate(order.id)
                      navigate("/client") // la réponse arrive dans la conversation en cours
                      onNavigate?.() // referme le drawer sur mobile : la réponse est dans la conversation
                    }}
                  >
                    Suivre
                  </Button>
                </li>
              ))}
            </ul>
          </>
        )}
      </SidebarGroupContent>
    </SidebarGroup>
  )
}

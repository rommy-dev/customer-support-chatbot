import { keepPreviousData, useQuery } from "@tanstack/react-query"
import { HistoryIcon } from "lucide-react"
import { Link, useParams } from "react-router"

import {
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
} from "@/components/ui/sidebar"
import { conversationApi } from "@/lib/conversation-api"

import { historyPath, historySubtitle, historyTitle } from "./history-model"
import { clientConversationQuery } from "./use-client-conversation"

/** Toutes les conversations du client, la conversation en cours comprise. */
export function ConversationHistory({ onNavigate }: { onNavigate?: () => void }) {
  const { data: current } = useQuery(clientConversationQuery)
  const { conversationId } = useParams()
  const history = useQuery({
    // La liste est relue quand la conversation affichée change ou change d'état.
    queryKey: ["client-history", current?.id, current?.state],
    queryFn: () => conversationApi.listMine(30),
    placeholderData: keepPreviousData,
    staleTime: 0,
  })
  const shownId = conversationId ? Number(conversationId) : current?.id

  return (
    <SidebarGroup>
      <SidebarGroupLabel>
        <HistoryIcon aria-hidden />
        <span className="ml-2">Historique</span>
      </SidebarGroupLabel>
      <SidebarGroupContent>
        {history.isPending ? (
          <p className="px-2 py-1 text-xs text-sidebar-foreground/70">Chargement…</p>
        ) : history.isError && !history.data ? (
          <p role="alert" className="px-2 py-1 text-xs text-sidebar-foreground/70">
            Impossible de charger l'historique.{" "}
            <button type="button" className="underline underline-offset-4" onClick={() => void history.refetch()}>
              Réessayer
            </button>
          </p>
        ) : (
          <SidebarMenu>
            {(history.data ?? []).map((conversation) => (
              <SidebarMenuItem key={conversation.id}>
                <SidebarMenuButton
                  isActive={conversation.id === shownId}
                  className="h-auto py-2"
                  render={
                    <Link
                      to={historyPath(conversation, current?.id)}
                      onClick={onNavigate}
                      aria-current={conversation.id === shownId ? "page" : undefined}
                    />
                  }
                >
                  <span className="flex min-w-0 flex-col gap-0.5">
                    <span className="truncate text-sm">{historyTitle(conversation)}</span>
                    <span className="flex items-center gap-1.5 truncate text-xs text-sidebar-foreground/70">
                      {conversation.is_active && (
                        <span className="size-1.5 shrink-0 rounded-full bg-success" aria-hidden />
                      )}
                      {historySubtitle(conversation)}
                    </span>
                  </span>
                </SidebarMenuButton>
              </SidebarMenuItem>
            ))}
          </SidebarMenu>
        )}
      </SidebarGroupContent>
    </SidebarGroup>
  )
}

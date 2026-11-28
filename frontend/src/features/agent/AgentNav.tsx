import { HomeIcon, LogOutIcon, MenuIcon } from "lucide-react"
import { useEffect, useId, useState } from "react"
import { Link, useParams } from "react-router"

import { Wordmark } from "@/components/brand/Wordmark"
import {
  Drawer,
  DrawerContent,
  DrawerDescription,
  DrawerTitle,
  DrawerTrigger,
} from "@/components/ui/drawer"
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuBadge,
  SidebarMenuButton,
  SidebarMenuItem,
} from "@/components/ui/sidebar"
import { Switch } from "@/components/ui/switch"
import { firstName, formatTime } from "@/features/client/conversation-model"
import { useAuthSession } from "@/hooks/use-auth-session"
import { ROLE_LABEL } from "@/lib/roles"
import { useAuthStore } from "@/stores/auth-store"

import { elapsed, reasonLabel, splitConversations } from "./agent-model"
import { useAvailability, useMyConversations, useQueue } from "./use-agent"

function initials(name: string): string {
  const parts = name.trim().split(/\s+/)
  return ((parts[0]?.[0] ?? "") + (parts.at(-1)?.[0] ?? "")).toUpperCase()
}

/** Heure courante, rafraîchie toutes les 30 s : les durées d'attente avancent seules. */
function useNow(intervalMs = 30_000): number {
  const [now, setNow] = useState(() => Date.now())
  useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), intervalMs)
    return () => clearInterval(id)
  }, [intervalMs])
  return now
}

function Availability() {
  const { isAvailable, setAvailable, pending } = useAvailability()
  const id = useId()
  return (
    <div className="mx-2 flex items-start gap-3 rounded-lg border border-sidebar-border px-3 py-3">
      <Switch
        id={id}
        checked={isAvailable}
        disabled={pending}
        onCheckedChange={(checked) => setAvailable(checked)}
        aria-describedby={`${id}-hint`}
        className="mt-0.5"
      />
      <div className="min-w-0">
        <label htmlFor={id} className="text-sm font-medium">
          {isAvailable ? "Disponible" : "Indisponible"}
        </label>
        <p id={`${id}-hint`} className="text-xs leading-snug text-sidebar-foreground/70">
          {isAvailable
            ? "Les nouvelles escalades vous sont affectées automatiquement."
            : "Vous ne recevez plus d'escalade automatique."}
        </p>
      </div>
    </div>
  )
}

/**
 * Menu de l'espace agent, identique dans la sidebar (desktop) et le drawer (mobile) :
 * disponibilité, file d'attente en direct, conversations du conseiller, compte.
 */
function AgentNavMenu({ onNavigate }: { onNavigate?: () => void }) {
  const user = useAuthStore((state) => state.user)
  const { logout } = useAuthSession()
  const { conversationId } = useParams()
  const currentId = conversationId ? Number(conversationId) : null
  const queue = useQueue()
  const mine = useMyConversations()
  const now = useNow()
  const { active, ended } = splitConversations(mine.data ?? [])

  return (
    <>
      <SidebarHeader className="gap-4 px-2 pt-5 pb-3">
        <div className="flex items-baseline gap-2 px-2">
          <Wordmark className="text-lg text-sidebar-foreground" />
          <span className="text-xs text-sidebar-foreground/70">Service client</span>
        </div>
        <Availability />
      </SidebarHeader>

      <SidebarContent>
        <SidebarGroup>
          <SidebarGroupLabel>File d'attente</SidebarGroupLabel>
          <SidebarGroupContent>
            {queue.isPending ? (
              <p className="px-2 py-1 text-xs text-sidebar-foreground/70">Chargement…</p>
            ) : (queue.data ?? []).length === 0 ? (
              <p className="mx-2 rounded-md border border-dashed border-sidebar-border px-3 py-3 text-xs leading-relaxed text-sidebar-foreground/70">
                Aucune demande en attente. Les nouvelles escalades apparaissent ici en direct.
              </p>
            ) : (
              <SidebarMenu>
                {(queue.data ?? []).map((item) => (
                  <SidebarMenuItem key={item.id}>
                    <SidebarMenuButton
                      isActive={currentId === item.conversation.id}
                      className="h-auto items-start py-2 pr-14"
                      render={<Link to={`/agent/conversations/${item.conversation.id}`} onClick={onNavigate} />}
                    >
                      <span className="flex min-w-0 flex-col gap-0.5 whitespace-normal">
                        <span className="truncate font-medium">{item.conversation.client.name}</span>
                        <span className="truncate text-xs text-sidebar-foreground/70">{reasonLabel(item.reason)}</span>
                      </span>
                    </SidebarMenuButton>
                    <SidebarMenuBadge className="top-2 tabular-nums" title="Temps d'attente">
                      {elapsed(item.created_at, now)}
                    </SidebarMenuBadge>
                  </SidebarMenuItem>
                ))}
              </SidebarMenu>
            )}
          </SidebarGroupContent>
        </SidebarGroup>

        <SidebarGroup>
          <SidebarGroupLabel>Mes conversations</SidebarGroupLabel>
          <SidebarGroupContent>
            {active.length === 0 ? (
              <p className="px-2 py-1 text-xs text-sidebar-foreground/70">Aucune conversation en cours.</p>
            ) : (
              <SidebarMenu>
                {active.map((conversation) => (
                  <SidebarMenuItem key={conversation.id}>
                    <SidebarMenuButton
                      isActive={currentId === conversation.id}
                      className="h-10"
                      render={<Link to={`/agent/conversations/${conversation.id}`} onClick={onNavigate} />}
                    >
                      <span className="size-1.5 shrink-0 rounded-full bg-sidebar-foreground" aria-hidden />
                      <span>{conversation.client.name}</span>
                    </SidebarMenuButton>
                    <SidebarMenuBadge className="tabular-nums">{formatTime(conversation.last_activity_at)}</SidebarMenuBadge>
                  </SidebarMenuItem>
                ))}
              </SidebarMenu>
            )}
          </SidebarGroupContent>
        </SidebarGroup>

        {ended.length > 0 && (
          <SidebarGroup>
            <SidebarGroupLabel>Terminées</SidebarGroupLabel>
            <SidebarGroupContent>
              <SidebarMenu>
                {ended.map((conversation) => (
                  <SidebarMenuItem key={conversation.id}>
                    <SidebarMenuButton
                      isActive={currentId === conversation.id}
                      className="h-9 text-sidebar-foreground/70"
                      render={<Link to={`/agent/conversations/${conversation.id}`} onClick={onNavigate} />}
                    >
                      <span>{firstName(conversation.client.name)}</span>
                    </SidebarMenuButton>
                    <SidebarMenuBadge className="text-sidebar-foreground/60 tabular-nums">
                      {formatTime(conversation.last_activity_at)}
                    </SidebarMenuBadge>
                  </SidebarMenuItem>
                ))}
              </SidebarMenu>
            </SidebarGroupContent>
          </SidebarGroup>
        )}
      </SidebarContent>

      <SidebarFooter className="border-t border-sidebar-border pt-3 pb-4">
        {user && (
          <div className="flex items-center gap-3 px-2 py-1.5">
            <span
              className="flex size-9 shrink-0 items-center justify-center rounded-full bg-sidebar-foreground text-sm font-semibold text-sidebar"
              aria-hidden
            >
              {initials(user.name)}
            </span>
            <div className="min-w-0">
              <p className="truncate text-sm font-medium">{user.name}</p>
              <p className="truncate text-xs text-sidebar-foreground/70">{ROLE_LABEL[user.role]}</p>
            </div>
          </div>
        )}
        <SidebarMenu>
          <SidebarMenuItem>
            <SidebarMenuButton className="h-10" render={<Link to="/" onClick={onNavigate} />}>
              <HomeIcon aria-hidden />
              <span>Accueil</span>
            </SidebarMenuButton>
          </SidebarMenuItem>
          <SidebarMenuItem>
            <SidebarMenuButton className="h-10" onClick={logout}>
              <LogOutIcon aria-hidden />
              <span>Déconnexion</span>
            </SidebarMenuButton>
          </SidebarMenuItem>
        </SidebarMenu>
      </SidebarFooter>
    </>
  )
}

/** Desktop (≥ 768px) : sidebar fixe à gauche. */
export function AgentSidebar() {
  return (
    <Sidebar
      collapsible="none"
      aria-label="Menu de l'espace agent"
      className="hidden h-svh border-r border-sidebar-border md:flex"
    >
      <AgentNavMenu />
    </Sidebar>
  )
}

/** Mobile (< 768px) : le même menu dans un drawer qui glisse depuis la gauche. */
export function AgentNavDrawer() {
  const [open, setOpen] = useState(false)
  return (
    <Drawer open={open} onOpenChange={setOpen} swipeDirection="left">
      <DrawerTrigger
        aria-label="Ouvrir le menu"
        className="-ml-1 flex size-10 shrink-0 items-center justify-center rounded-lg text-ink-foreground transition-colors hover:bg-ink-foreground/10 md:hidden"
      >
        <MenuIcon className="size-5" aria-hidden />
      </DrawerTrigger>
      <DrawerContent className="dark bg-sidebar text-sidebar-foreground [--sidebar-ring:var(--ink-foreground)]">
        <DrawerTitle className="sr-only">Menu de l'espace agent</DrawerTitle>
        <DrawerDescription className="sr-only">Disponibilité, file d'attente et conversations.</DrawerDescription>
        <nav aria-label="Menu de l'espace agent" className="flex h-full w-full flex-col">
          <AgentNavMenu onNavigate={() => setOpen(false)} />
        </nav>
      </DrawerContent>
    </Drawer>
  )
}

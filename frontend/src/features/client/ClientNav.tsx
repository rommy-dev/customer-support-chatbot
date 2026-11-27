import { HistoryIcon, HomeIcon, LogOutIcon, MenuIcon, SquarePenIcon } from "lucide-react"
import { useState } from "react"
import { Link } from "react-router"

import { Wordmark } from "@/components/brand/Wordmark"
import { ConfirmDialog } from "@/components/chat/ConfirmDialog"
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
  SidebarMenuButton,
  SidebarMenuItem,
} from "@/components/ui/sidebar"
import { useAuthSession } from "@/hooks/use-auth-session"
import { ROLE_LABEL } from "@/lib/roles"
import { useAuthStore } from "@/stores/auth-store"

import { useConversationControls } from "./use-client-conversation"

function initials(name: string): string {
  const parts = name.trim().split(/\s+/)
  return ((parts[0]?.[0] ?? "") + (parts.at(-1)?.[0] ?? "")).toUpperCase()
}

/**
 * Menu de l'espace client, identique dans la sidebar (desktop) et le drawer (mobile).
 * `onNavigate` referme le drawer après un choix.
 */
function ClientNavMenu({ onNavigate }: { onNavigate?: () => void }) {
  const user = useAuthStore((state) => state.user)
  const { logout } = useAuthSession()
  const controls = useConversationControls()
  const [confirming, setConfirming] = useState(false)
  // Avec un conseiller, ou dans une conversation tout juste ouverte, il n'y a rien à recommencer.
  const blockedReason = controls.withAgent
    ? "Un conseiller s'occupe de vous"
    : controls.isFresh
      ? "Déjà une nouvelle conversation"
      : null

  return (
    <>
      <SidebarHeader className="px-4 pt-5 pb-3">
        <Wordmark className="text-lg text-sidebar-foreground" />
      </SidebarHeader>

      <SidebarContent>
        <SidebarGroup>
          <SidebarGroupContent>
            <SidebarMenu>
              <SidebarMenuItem>
                <SidebarMenuButton
                  size="lg"
                  className="h-auto min-h-10 items-start py-2.5 font-medium [&>span:last-child]:overflow-visible [&>span:last-child]:whitespace-normal [&>svg]:mt-0.5"
                  disabled={controls.starting || blockedReason !== null}
                  aria-describedby={blockedReason ? "new-conversation-hint" : undefined}
                  onClick={() => {
                    if (controls.canEnd) {
                      setConfirming(true) // la conversation en cours sera terminée : on confirme
                      return
                    }
                    void controls.startNew()
                    onNavigate?.()
                  }}
                >
                  <SquarePenIcon aria-hidden />
                  <span className="flex flex-col gap-0.5 whitespace-normal">
                    Nouvelle conversation
                    {blockedReason && (
                      <span id="new-conversation-hint" className="text-xs font-normal text-sidebar-foreground/70">
                        {blockedReason}
                      </span>
                    )}
                  </span>
                </SidebarMenuButton>
                <ConfirmDialog
                  open={confirming}
                  onOpenChange={setConfirming}
                  title="Commencer une nouvelle conversation ?"
                  description="La conversation en cours sera terminée. Vous ne pourrez plus y écrire."
                  confirmLabel="Terminer et recommencer"
                  pending={controls.starting}
                  onConfirm={() => {
                    void controls.startNew()
                    onNavigate?.()
                  }}
                />
              </SidebarMenuItem>
              <SidebarMenuItem>
                <SidebarMenuButton className="h-10" render={<Link to="/" onClick={onNavigate} />}>
                  <HomeIcon aria-hidden />
                  <span>Accueil</span>
                </SidebarMenuButton>
              </SidebarMenuItem>
            </SidebarMenu>
          </SidebarGroupContent>
        </SidebarGroup>

        <SidebarGroup>
          <SidebarGroupLabel>
            <HistoryIcon aria-hidden />
            <span className="ml-2">Historique</span>
          </SidebarGroupLabel>
          <SidebarGroupContent>
            {/* Placeholder : la consultation des conversations passées n'est pas encore implémentée. */}
            <p className="mx-2 rounded-md border border-dashed border-sidebar-border px-3 py-3 text-xs leading-relaxed text-sidebar-foreground/70">
              Bientôt disponible : vos conversations passées s'afficheront ici.
            </p>
          </SidebarGroupContent>
        </SidebarGroup>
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

/** Desktop (≥ 768px) : sidebar fixe à gauche, toujours visible. */
export function ClientSidebar() {
  return (
    <Sidebar collapsible="none" aria-label="Menu de l'espace client" className="hidden h-svh border-r border-sidebar-border md:flex">
      <ClientNavMenu />
    </Sidebar>
  )
}

/** Mobile (< 768px) : le même menu dans un drawer qui glisse depuis la gauche. */
export function ClientNavDrawer() {
  const [open, setOpen] = useState(false)
  return (
    <Drawer open={open} onOpenChange={setOpen} swipeDirection="left">
      <DrawerTrigger
        aria-label="Ouvrir le menu"
        className="-ml-1 flex size-10 shrink-0 items-center justify-center rounded-lg text-ink-foreground transition-colors hover:bg-ink-foreground/10 md:hidden"
      >
        <MenuIcon className="size-5" aria-hidden />
      </DrawerTrigger>
      {/* Le drawer est rendu hors de l'espace client (portail) : il reprend le thème sombre. */}
      <DrawerContent className="dark bg-sidebar text-sidebar-foreground [--sidebar-ring:var(--ink-foreground)]">
        <DrawerTitle className="sr-only">Menu de l'espace client</DrawerTitle>
        <DrawerDescription className="sr-only">
          Nouvelle conversation, accueil, historique et compte.
        </DrawerDescription>
        <nav aria-label="Menu de l'espace client" className="flex h-full w-full flex-col">
          <ClientNavMenu onNavigate={() => setOpen(false)} />
        </nav>
      </DrawerContent>
    </Drawer>
  )
}

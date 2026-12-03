import { ChevronsUpDownIcon, HomeIcon, LogOutIcon, UserIcon } from "lucide-react"
import { useState } from "react"
import { Link, useLocation } from "react-router"

import { ConfirmDialog } from "@/components/chat/ConfirmDialog"
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover"
import { SidebarMenu, SidebarMenuButton, SidebarMenuItem } from "@/components/ui/sidebar"
import { useAuthSession } from "@/hooks/use-auth-session"
import { ROLE_HOME, ROLE_LABEL } from "@/lib/roles"
import { initials } from "@/lib/utils"
import { useAuthStore } from "@/stores/auth-store"

export function UserMenu({ onNavigate }: { onNavigate?: () => void }) {
  const user = useAuthStore((state) => state.user)
  const { logout } = useAuthSession()
  const [open, setOpen] = useState(false)
  const [confirmingLogout, setConfirmingLogout] = useState(false)
  const { pathname } = useLocation()

  if (!user) return null

  const profilePath = `${ROLE_HOME[user.role]}/profile`
  const closeMenu = () => {
    setOpen(false)
    onNavigate?.()
  }

  return (
    <SidebarMenu>
      <SidebarMenuItem>
        <Popover open={open} onOpenChange={setOpen}>
          <PopoverTrigger render={<SidebarMenuButton size="lg" className="gap-3" />}>
            <span
              className="flex size-9 shrink-0 items-center justify-center rounded-full bg-sidebar-foreground text-sm font-semibold text-sidebar"
              aria-hidden
            >
              {initials(user.name)}
            </span>
            <span className="flex min-w-0 flex-1 flex-col">
              <span className="truncate font-medium">{user.name}</span>
              <span className="truncate text-xs text-sidebar-foreground/70">{ROLE_LABEL[user.role]}</span>
            </span>
            <ChevronsUpDownIcon className="text-sidebar-foreground/70" aria-hidden />
          </PopoverTrigger>
          {/* Rendu hors de la sidebar (portail) : il reprend le thème sombre. */}
          <PopoverContent
            side="top"
            sideOffset={20}
            aria-label="Menu du compte"
            className="dark bg-secondary w-(--anchor-width) gap-0 p-1 [--sidebar-ring:var(--ink-foreground)]"
          >
            <SidebarMenu>
              <SidebarMenuItem>
                <SidebarMenuButton
                  className="h-10"
                  isActive={pathname === profilePath}
                  render={<Link to={profilePath} onClick={closeMenu} />}
                >
                  <UserIcon aria-hidden />
                  <span>Profil</span>
                </SidebarMenuButton>
              </SidebarMenuItem>
              <SidebarMenuItem>
                <SidebarMenuButton
                  className="h-10"
                  render={<Link to="/" onClick={closeMenu} />}
                >
                  <HomeIcon aria-hidden />
                  <span>Accueil</span>
                </SidebarMenuButton>
              </SidebarMenuItem>
              <SidebarMenuItem>
                <SidebarMenuButton
                  className="h-10"
                  onClick={() => {
                    setOpen(false)
                    setConfirmingLogout(true)
                  }}
                >
                  <LogOutIcon aria-hidden />
                  <span>Déconnexion</span>
                </SidebarMenuButton>
              </SidebarMenuItem>
            </SidebarMenu>
          </PopoverContent>
        </Popover>
        {/* Hors du popover : la fenêtre reste ouverte quand le menu se referme. */}
        <ConfirmDialog
          open={confirmingLogout}
          onOpenChange={setConfirmingLogout}
          title="Se déconnecter ?"
          description="Vous devrez saisir à nouveau votre email et votre mot de passe pour revenir."
          confirmLabel="Se déconnecter"
          onConfirm={logout}
        />
      </SidebarMenuItem>
    </SidebarMenu>
  )
}

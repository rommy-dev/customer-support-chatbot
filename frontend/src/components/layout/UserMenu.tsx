import { ChevronsUpDownIcon, HomeIcon, LogOutIcon, UserIcon } from "lucide-react"
import { useState } from "react"
import { Link } from "react-router"

import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover"
import { SidebarMenu, SidebarMenuButton, SidebarMenuItem } from "@/components/ui/sidebar"
import { useAuthSession } from "@/hooks/use-auth-session"
import { ROLE_LABEL } from "@/lib/roles"
import { useAuthStore } from "@/stores/auth-store"

function initials(name: string): string {
  const parts = name.trim().split(/\s+/)
  return ((parts[0]?.[0] ?? "") + (parts.at(-1)?.[0] ?? "")).toUpperCase()
}


export function UserMenu({ onNavigate }: { onNavigate?: () => void }) {
  const user = useAuthStore((state) => state.user)
  const { logout } = useAuthSession()
  const [open, setOpen] = useState(false)

  if (!user) return null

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
                {/* Placeholder : la page de profil n'est pas encore implémentée. */}
                <SidebarMenuButton className="h-10" disabled>
                  <UserIcon aria-hidden />
                  <span>Profil</span>
                  <span className="ml-auto text-xs">Bientôt</span>
                </SidebarMenuButton>
              </SidebarMenuItem>
              <SidebarMenuItem>
                <SidebarMenuButton
                  className="h-10"
                  render={
                    <Link
                      to="/"
                      onClick={() => {
                        setOpen(false)
                        onNavigate?.()
                      }}
                    />
                  }
                >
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
          </PopoverContent>
        </Popover>
      </SidebarMenuItem>
    </SidebarMenu>
  )
}

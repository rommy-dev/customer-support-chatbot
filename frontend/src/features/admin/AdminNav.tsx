import { LayoutDashboardIcon, MenuIcon, ScrollTextIcon, UsersIcon } from "lucide-react"
import { useState } from "react"
import { Link, useLocation } from "react-router"

import { Wordmark } from "@/components/brand/Wordmark"
import { UserMenu } from "@/components/layout/UserMenu"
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

// La navigation s'enrichira avec les prochaines pages (statistiques, FAQ…).
const LINKS = [
  { to: "/admin", label: "Tableau de bord", icon: LayoutDashboardIcon },
  { to: "/admin/journal", label: "Journal", icon: ScrollTextIcon },
  { to: "/admin/users", label: "Utilisateurs", icon: UsersIcon },
]

/** Menu de l'espace admin, identique dans la sidebar (desktop) et le drawer (mobile). */
function AdminNavMenu({ onNavigate }: { onNavigate?: () => void }) {
  const { pathname } = useLocation()

  return (
    <>
      <SidebarHeader className="px-4 pt-5 pb-3">
        <div className="flex items-center justify-between">
          <Wordmark className="text-lg text-sidebar-foreground" />
          <span className="text-xs text-sidebar-foreground/70">Administration</span>
        </div>
      </SidebarHeader>

      <SidebarContent>
        <SidebarGroup>
          <SidebarGroupLabel>Supervision</SidebarGroupLabel>
          <SidebarGroupContent>
            <SidebarMenu>
              {LINKS.map(({ to, label, icon: Icon }) => {
                // « Journal » reste actif sur le détail d'une conversation.
                const active = pathname === to || (to !== "/admin" && pathname.startsWith(`${to}/`))
                return (
                  <SidebarMenuItem key={to}>
                    <SidebarMenuButton
                      isActive={active}
                      className="h-10"
                      render={<Link to={to} onClick={onNavigate} aria-current={active ? "page" : undefined} />}
                    >
                      <Icon aria-hidden />
                      <span>{label}</span>
                    </SidebarMenuButton>
                  </SidebarMenuItem>
                )
              })}
            </SidebarMenu>
          </SidebarGroupContent>
        </SidebarGroup>
      </SidebarContent>

      <SidebarFooter className="border-t border-sidebar-border pt-3 pb-4">
        <UserMenu onNavigate={onNavigate} />
      </SidebarFooter>
    </>
  )
}

/** Desktop (≥ 768px) : sidebar fixe à gauche. */
export function AdminSidebar() {
  return (
    <Sidebar
      collapsible="none"
      aria-label="Menu de l'espace administrateur"
      className="hidden h-svh border-r border-sidebar-border md:flex"
    >
      <AdminNavMenu />
    </Sidebar>
  )
}

/** Mobile (< 768px) : le même menu dans un drawer qui glisse depuis la droite. */
export function AdminNavDrawer() {
  const [open, setOpen] = useState(false)
  return (
    <Drawer open={open} onOpenChange={setOpen} swipeDirection="right">
      <DrawerTrigger
        aria-label="Ouvrir le menu"
        className="-mr-1 flex size-10 shrink-0 items-center justify-center rounded-lg text-ink-foreground transition-colors hover:bg-ink-foreground/10 md:hidden"
      >
        <MenuIcon className="size-5" aria-hidden />
      </DrawerTrigger>
      <DrawerContent className="dark bg-sidebar text-sidebar-foreground [--sidebar-ring:var(--ink-foreground)]">
        <DrawerTitle className="sr-only">Menu de l'espace administrateur</DrawerTitle>
        <DrawerDescription className="sr-only">Tableau de bord, journal, utilisateurs et compte.</DrawerDescription>
        <nav aria-label="Menu de l'espace administrateur" className="flex h-full w-full flex-col">
          <AdminNavMenu onNavigate={() => setOpen(false)} />
        </nav>
      </DrawerContent>
    </Drawer>
  )
}

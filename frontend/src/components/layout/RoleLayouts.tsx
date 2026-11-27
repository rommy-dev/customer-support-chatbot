import { HeadsetIcon, LayoutDashboardIcon } from "lucide-react"
import { Outlet } from "react-router"

import { type NavItem, Navbar } from "@/components/layout/Navbar"
import { SidebarProvider } from "@/components/ui/sidebar"
import { ClientSidebar } from "@/features/client/ClientNav"

// Un layout par rôle : même structure, navigation différente.
// Les liens s'enrichiront au fil des sprints (journal, statistiques, FAQ…).
const AGENT_NAV: NavItem[] = [{ to: "/agent", label: "File d'attente", icon: HeadsetIcon }]
const ADMIN_NAV: NavItem[] = [
  { to: "/admin", label: "Tableau de bord", icon: LayoutDashboardIcon },
]

function AppShell({ nav }: { nav: NavItem[] }) {
  return (
    <div className="flex min-h-svh flex-col bg-background">
      <Navbar items={nav} />
      <div className="mx-auto w-full max-w-6xl flex-1 p-4">
        <Outlet />
      </div>
    </div>
  )
}

/**
 * Espace client : la conversation occupe tout l'écran, sur la scène encre.
 * Desktop : sidebar shadcn à gauche (menu du client). Mobile : le même menu dans un
 * drawer, ouvert depuis le bandeau de la conversation. Pas de barre du haut.
 * `dark` : les composants shadcn (sidebar, drawer) prennent les jetons sombres.
 */
export function ClientLayout() {
  return (
    <SidebarProvider className="dark bg-ink h-svh text-ink-foreground [--sidebar-ring:var(--ink-foreground)]">
      <ClientSidebar />
      {/* Faisceau de la scène (DESIGN.md) : une lumière douce tombe sur la colonne de conversation. */}
      <main className="flex min-h-0 min-w-0 flex-1 flex-col bg-[radial-gradient(44rem_28rem_at_50%_-6rem,oklch(0.6_0.01_260/0.12),transparent_70%)]">
        <Outlet />
      </main>
    </SidebarProvider>
  )
}

export function AgentLayout() {
  return <AppShell nav={AGENT_NAV} />
}

export function AdminLayout() {
  return <AppShell nav={ADMIN_NAV} />
}

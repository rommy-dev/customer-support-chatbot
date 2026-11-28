import { LayoutDashboardIcon } from "lucide-react"
import type { CSSProperties } from "react"
import { Outlet } from "react-router"

import { type NavItem, Navbar } from "@/components/layout/Navbar"
import { SidebarProvider } from "@/components/ui/sidebar"
import { AgentSidebar } from "@/features/agent/AgentNav"
import { useAgentRealtime } from "@/features/agent/use-agent"
import { ClientSidebar } from "@/features/client/ClientNav"

// Un layout par rôle : même structure, navigation différente.
// Les liens s'enrichiront au fil des sprints (journal, statistiques, FAQ…).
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

/**
 * Espace agent : même scène que le client, vue de l'autre côté du comptoir.
 * Sidebar (disponibilité, file d'attente, conversations) et conversation au centre.
 * Le temps réel est branché ici une seule fois pour tout l'espace.
 */
export function AgentLayout() {
  useAgentRealtime()
  return (
    <SidebarProvider
      style={{ "--sidebar-width": "18rem" } as CSSProperties}
      className="dark bg-ink h-svh text-ink-foreground [--sidebar-ring:var(--ink-foreground)]"
    >
      <AgentSidebar />
      <main className="flex min-h-0 min-w-0 flex-1 flex-col bg-[radial-gradient(44rem_28rem_at_50%_-6rem,oklch(0.6_0.01_260/0.12),transparent_70%)]">
        <Outlet />
      </main>
    </SidebarProvider>
  )
}

export function AdminLayout() {
  return <AppShell nav={ADMIN_NAV} />
}

import { HeadsetIcon, LayoutDashboardIcon, MessageCircleIcon } from "lucide-react"
import { Outlet } from "react-router"

import { type NavItem, Navbar } from "@/components/layout/Navbar"

// Un layout par rôle : même structure, navigation différente.
// Les liens s'enrichiront au fil des sprints (journal, statistiques, FAQ…).
const CLIENT_NAV: NavItem[] = [{ to: "/client", label: "Assistance", icon: MessageCircleIcon }]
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
 * Hauteur fixe (`h-svh`) : seule la liste des messages défile, le compositeur reste en bas.
 */
export function ClientLayout() {
  return (
    <div className="bg-ink flex h-svh flex-col text-ink-foreground">
      <Navbar items={CLIENT_NAV} tone="ink" containerClassName="max-w-[44rem] sm:px-6" />
      {/* Faisceau de la scène (DESIGN.md) : une lumière douce tombe sur la colonne de conversation. */}
      <main className="flex min-h-0 flex-1 flex-col bg-[radial-gradient(44rem_28rem_at_50%_-6rem,oklch(0.6_0.01_260/0.12),transparent_70%)]">
        <Outlet />
      </main>
    </div>
  )
}

export function AgentLayout() {
  return <AppShell nav={AGENT_NAV} />
}

export function AdminLayout() {
  return <AppShell nav={ADMIN_NAV} />
}

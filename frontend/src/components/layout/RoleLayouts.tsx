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

export function ClientLayout() {
  return <AppShell nav={CLIENT_NAV} />
}

export function AgentLayout() {
  return <AppShell nav={AGENT_NAV} />
}

export function AdminLayout() {
  return <AppShell nav={ADMIN_NAV} />
}

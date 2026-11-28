import type { CSSProperties } from "react"
import { Outlet, useLocation } from "react-router"

import { SidebarProvider } from "@/components/ui/sidebar"
import { AdminNavDrawer, AdminSidebar } from "@/features/admin/AdminNav"
import { useAdminRealtime } from "@/features/admin/use-journal"
import { AgentSidebar } from "@/features/agent/AgentNav"
import { useAgentRealtime } from "@/features/agent/use-agent"
import { ClientSidebar } from "@/features/client/ClientNav"

// Un layout par rôle : même structure (sidebar, drawer sur mobile), menu différent.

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

/**
 * Espace admin : même scène que le client et l'agent. Les pages défilent à droite de la
 * sidebar ; sur mobile, le bandeau du haut ouvre le menu.
 */
export function AdminLayout() {
  useAdminRealtime()
  const { pathname } = useLocation()
  return (
    <SidebarProvider className="dark bg-ink h-svh text-ink-foreground [--sidebar-ring:var(--ink-foreground)]">
      <AdminSidebar />
      <main className="flex min-h-0 min-w-0 flex-1 flex-col bg-[radial-gradient(44rem_28rem_at_50%_-6rem,oklch(0.6_0.01_260/0.12),transparent_70%)]">
        <div className="flex items-center justify-between gap-3 border-b border-ink-border px-4 py-3 md:hidden">
          <p className="font-semibold">Administration</p>
          <AdminNavDrawer />
        </div>
        {/* La clé remet le défilement en haut à chaque changement de page. */}
        <div key={pathname} className="min-h-0 flex-1 overflow-y-auto">
          {/* Tableau de bord et comptes en pleine largeur ; le journal reste une colonne de lecture. */}
          <div className={pathname === "/admin" || pathname === "/admin/users" ? "w-full p-3 sm:p-4 lg:p-6" : "mx-auto w-full max-w-4xl px-4 py-6 sm:px-6 md:py-10"}>
            <Outlet />
          </div>
        </div>
      </main>
    </SidebarProvider>
  )
}

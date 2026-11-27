import { Navigate, Outlet, useLocation } from "react-router"

import type { RedirectState } from "@/hooks/use-auth-session"
import { ROLE_HOME } from "@/lib/roles"
import { useAuthStore } from "@/stores/auth-store"
import type { UserRole } from "@/types/user"

interface ProtectedRouteProps {
  /** Rôles autorisés. Absent : tout utilisateur connecté. */
  roles?: UserRole[]
}

/**
 * Garde de route :
 * - non connecté → /login (en mémorisant la page demandée) ;
 * - connecté mais rôle non autorisé → accueil de son propre rôle.
 *
 * Elle réagit aussi à une déconnexion en cours de route (ex. 401 → logout dans api.ts).
 * Rappel : c'est le backend qui protège vraiment les données ; ce garde ne fait que
 * l'ergonomie.
 */
export function ProtectedRoute({ roles }: ProtectedRouteProps) {
  const user = useAuthStore((state) => state.user)
  const location = useLocation()

  if (!user) {
    const state: RedirectState = { from: location.pathname }
    return <Navigate to="/login" state={state} replace />
  }
  if (roles && !roles.includes(user.role)) {
    return <Navigate to={ROLE_HOME[user.role]} replace />
  }
  return <Outlet />
}

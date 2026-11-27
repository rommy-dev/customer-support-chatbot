import { useQueryClient } from "@tanstack/react-query"
import { useLocation, useNavigate } from "react-router"

import { ROLE_HOME } from "@/lib/roles"
import { useAuthStore } from "@/stores/auth-store"
import type { TokenResponse } from "@/types/user"

/** Page demandée avant la redirection vers /login (posée par ProtectedRoute). */
export interface RedirectState {
  from?: string
}

/** Ouverture et fermeture de session, avec la navigation qui va avec. */
export function useAuthSession() {
  const navigate = useNavigate()
  const location = useLocation()
  const queryClient = useQueryClient()
  const setSession = useAuthStore((state) => state.setSession)
  const clearSession = useAuthStore((state) => state.logout)

  /** Après login ou register : retour à la page demandée, sinon accueil du rôle. */
  const startSession = (session: TokenResponse) => {
    setSession(session)
    const from = (location.state as RedirectState | null)?.from
    navigate(from ?? ROLE_HOME[session.user.role], { replace: true })
  }

  const logout = () => {
    clearSession()
    queryClient.clear() // aucune donnée du compte précédent ne doit rester en cache
    navigate("/login", { replace: true })
  }

  return { startSession, logout }
}

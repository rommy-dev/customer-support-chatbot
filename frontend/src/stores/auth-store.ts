import { create } from "zustand"
import { persist } from "zustand/middleware"

import type { TokenResponse, User } from "@/types/user"

interface AuthState {
  token: string | null
  user: User | null
  /** Enregistre la session renvoyée par /auth/login ou /auth/register. */
  setSession: (session: TokenResponse) => void
  /** Met à jour le profil (ex. après /auth/me ou un changement de disponibilité). */
  setUser: (user: User) => void
  logout: () => void
}

/** Date d'expiration (en ms) lue dans le champ `exp` du JWT, sans vérifier la signature. */
function tokenExpiresAt(token: string): number | null {
  try {
    const payload = token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/")
    const { exp } = JSON.parse(atob(payload)) as { exp?: number }
    return typeof exp === "number" ? exp * 1000 : null
  } catch {
    return null
  }
}

export function isTokenExpired(token: string): boolean {
  const expiresAt = tokenExpiresAt(token)
  return expiresAt === null || expiresAt <= Date.now()
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      token: null,
      user: null,
      setSession: ({ access_token, user }) => set({ token: access_token, user }),
      setUser: (user) => set({ user }),
      logout: () => set({ token: null, user: null }),
    }),
    {
      name: "tsenako-auth", // clé dans le localStorage
      partialize: ({ token, user }) => ({ token, user }),
      // Au rechargement de la page, une session expirée est effacée tout de suite.
      onRehydrateStorage: () => (state) => {
        if (state?.token && isTokenExpired(state.token)) state.logout()
      },
    },
  ),
)

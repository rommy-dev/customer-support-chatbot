import { Navigate } from "react-router"

import { ROLE_HOME } from "@/lib/roles"
import { useAuthStore } from "@/stores/auth-store"

/** Route « / » : envoie vers l'espace du rôle connecté, sinon vers la connexion. */
export function RootRedirect() {
  const user = useAuthStore((state) => state.user)
  return <Navigate to={user ? ROLE_HOME[user.role] : "/login"} replace />
}

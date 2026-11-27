import { Navigate, Outlet } from "react-router"

import { ROLE_HOME } from "@/lib/roles"
import { useAuthStore } from "@/stores/auth-store"

/** Pages /login et /register : un utilisateur déjà connecté est renvoyé vers son espace. */
export function GuestRoute() {
  const user = useAuthStore((state) => state.user)
  return user ? <Navigate to={ROLE_HOME[user.role]} replace /> : <Outlet />
}

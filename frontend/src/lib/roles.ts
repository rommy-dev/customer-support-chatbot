import type { UserRole } from "@/types/user"

/** Page d'accueil de chaque rôle après connexion. */
export const ROLE_HOME: Record<UserRole, string> = {
  client: "/client",
  agent: "/agent",
  admin: "/admin",
}

export const ROLE_LABEL: Record<UserRole, string> = {
  client: "Client",
  agent: "Agent",
  admin: "Administrateur",
}

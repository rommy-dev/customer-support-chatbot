import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { toast } from "sonner"

import { adminApi } from "@/lib/admin-api"
import { getApiErrorMessage } from "@/lib/api"
import type { User } from "@/types/user"

const USERS_KEY = ["admin", "users"] as const
const REFRESH_MS = 15_000

/** Liste relue toute seule (inscriptions, disponibilité des conseillers). */
export function useUsers() {
  return useQuery({ queryKey: USERS_KEY, queryFn: adminApi.users, staleTime: 0, refetchInterval: REFRESH_MS })
}

/** Après une écriture, on relit tout l'espace admin : les comptes figurent aussi au tableau de bord. */
function useRefreshAdmin() {
  const queryClient = useQueryClient()
  return () => queryClient.invalidateQueries({ queryKey: ["admin"] })
}

export function useCreateUser(onCreated: () => void) {
  const refresh = useRefreshAdmin()
  return useMutation({
    mutationFn: adminApi.createUser,
    onSuccess: (user) => {
      toast.success(`Compte de ${user.name} créé`)
      void refresh()
      onCreated()
    },
  })
}

export function useSetUserActive() {
  const refresh = useRefreshAdmin()
  return useMutation({
    mutationFn: ({ user, isActive }: { user: User; isActive: boolean }) => adminApi.setUserActive(user.id, isActive),
    onSuccess: (user) => {
      toast.success(user.is_active ? `${user.name} peut de nouveau se connecter` : `Compte de ${user.name} désactivé`)
      void refresh()
    },
    onError: (error) => toast.error("Compte non modifié", { description: getApiErrorMessage(error) }),
  })
}

export function useSetAgentAvailability() {
  const refresh = useRefreshAdmin()
  return useMutation({
    mutationFn: ({ user, isAvailable }: { user: User; isAvailable: boolean }) =>
      adminApi.setAgentAvailability(user.id, isAvailable),
    onSuccess: (user) => {
      toast.success(`${user.name} est maintenant ${user.is_available ? "disponible" : "indisponible"}`)
      void refresh()
    },
    onError: (error) => toast.error("Disponibilité non modifiée", { description: getApiErrorMessage(error) }),
  })
}

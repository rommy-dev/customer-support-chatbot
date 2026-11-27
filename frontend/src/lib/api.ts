import axios, { isAxiosError } from "axios"

import { useAuthStore } from "@/stores/auth-store"

export const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000/api"

/** Instance Axios unique pour tous les appels au backend FastAPI. */
export const api = axios.create({
  baseURL: API_URL,
  headers: { "Content-Type": "application/json" },
  timeout: 15_000,
})

// Requête : ajoute le jeton de l'utilisateur connecté.
api.interceptors.request.use((config) => {
  const { token } = useAuthStore.getState()
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// Réponse : un 401 sur une requête authentifiée signifie que le jeton est expiré ou
// invalide → on déconnecte. Les gardes de route renvoient alors vers /login.
// (Un 401 sur /auth/login, sans jeton, est juste un mauvais mot de passe.)
api.interceptors.response.use(
  (response) => response,
  (error: unknown) => {
    if (
      isAxiosError(error) &&
      error.response?.status === 401 &&
      error.config?.headers?.Authorization
    ) {
      useAuthStore.getState().logout()
    }
    return Promise.reject(error)
  },
)

interface ValidationIssue {
  loc: (string | number)[]
  msg: string
}

/** Message lisible à partir d'une erreur Axios (champ `detail` de FastAPI). */
export function getApiErrorMessage(error: unknown): string {
  if (!isAxiosError(error)) return "Une erreur inattendue est survenue."
  if (!error.response) return "Le serveur ne répond pas. Vérifiez qu'il est démarré."

  const detail: unknown = error.response.data?.detail
  if (typeof detail === "string") return detail
  if (Array.isArray(detail) && detail.length > 0) {
    // Erreur 422 de validation : liste de { loc, msg }
    return (detail as ValidationIssue[])
      .map((issue) => `${issue.loc.at(-1)} : ${issue.msg}`)
      .join("\n")
  }
  return `Erreur ${error.response.status}`
}

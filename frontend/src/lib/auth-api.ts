import { api } from "@/lib/api"
import type { LoginPayload, RegisterPayload, TokenResponse, User } from "@/types/user"

// Appels aux routes /api/auth du backend.
export const authApi = {
  login: async (payload: LoginPayload) =>
    (await api.post<TokenResponse>("/auth/login", payload)).data,

  register: async (payload: RegisterPayload) =>
    (await api.post<TokenResponse>("/auth/register", payload)).data,

  me: async () => (await api.get<User>("/auth/me")).data,
}

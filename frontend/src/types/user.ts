// Miroir des schémas Pydantic du backend (app/schemas/user.py et auth.py).

export type UserRole = "client" | "agent" | "admin"

export interface User {
  id: number
  name: string
  email: string
  role: UserRole
  is_available: boolean
  is_active: boolean
  created_at: string // ISO 8601 avec fuseau, ex. "2026-11-27T08:47:01+03:00"
}

export interface TokenResponse {
  access_token: string
  token_type: "bearer"
  user: User
}

export interface LoginPayload {
  email: string
  password: string
}

export interface RegisterPayload extends LoginPayload {
  name: string
}

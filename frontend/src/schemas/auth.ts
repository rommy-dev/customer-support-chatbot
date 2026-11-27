import { z } from "zod"

// Mêmes règles que le backend (app/schemas/auth.py) : l'utilisateur voit l'erreur
// avant même d'envoyer la requête.
const email = z.string().trim().min(1, "L'email est obligatoire").pipe(z.email("Email invalide"))

const password = z
  .string()
  .min(8, "8 caractères minimum")
  .max(128, "128 caractères maximum")

export const loginSchema = z.object({
  email,
  password: z.string().min(1, "Le mot de passe est obligatoire"),
})

export const registerSchema = z
  .object({
    name: z
      .string()
      .trim()
      .min(2, "2 caractères minimum")
      .max(100, "100 caractères maximum"),
    email,
    password,
    confirmPassword: z.string(),
  })
  .refine((data) => data.password === data.confirmPassword, {
    message: "Les mots de passe ne correspondent pas",
    path: ["confirmPassword"],
  })

export type LoginFormValues = z.infer<typeof loginSchema>
export type RegisterFormValues = z.infer<typeof registerSchema>

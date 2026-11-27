import { zodResolver } from "@hookform/resolvers/zod"
import { useMutation } from "@tanstack/react-query"
import { Loader2Icon } from "lucide-react"
import { useForm } from "react-hook-form"
import { Link } from "react-router"
import { toast } from "sonner"

import { AuthCard } from "@/components/auth/AuthCard"
import { FormError } from "@/components/form-error"
import { FormField } from "@/components/form-field"
import { Button } from "@/components/ui/button"
import { useAuthSession } from "@/hooks/use-auth-session"
import { getApiErrorMessage } from "@/lib/api"
import { authApi } from "@/lib/auth-api"
import { type RegisterFormValues, registerSchema } from "@/schemas/auth"

export default function RegisterPage() {
  const { startSession } = useAuthSession()
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<RegisterFormValues>({
    resolver: zodResolver(registerSchema),
    defaultValues: { name: "", email: "", password: "", confirmPassword: "" },
  })

  // L'inscription renvoie directement un jeton : le client est connecté tout de suite.
  const signUp = useMutation({
    mutationFn: authApi.register,
    onSuccess: (session) => {
      toast.success(`Bienvenue ${session.user.name} !`)
      startSession(session)
    },
  })

  return (
    <AuthCard
      title="Créer un compte client"
      description="Pour discuter avec notre assistant et suivre vos commandes."
      footer={
        <span>
          Déjà inscrit ?{" "}
          <Link to="/login" className="font-medium text-foreground underline">
            Se connecter
          </Link>
        </span>
      }
    >
      <form
        noValidate
        className="grid gap-4"
        onSubmit={handleSubmit(({ name, email, password }) =>
          signUp.mutate({ name, email, password }),
        )}
      >
        <FormError message={signUp.isError ? getApiErrorMessage(signUp.error) : null} />
        <FormField
          id="name"
          label="Nom complet"
          autoComplete="name"
          autoFocus
          error={errors.name?.message}
          {...register("name")}
        />
        <FormField
          id="email"
          label="Email"
          type="email"
          autoComplete="email"
          error={errors.email?.message}
          {...register("email")}
        />
        <FormField
          id="password"
          label="Mot de passe"
          type="password"
          autoComplete="new-password"
          error={errors.password?.message}
          {...register("password")}
        />
        <FormField
          id="confirmPassword"
          label="Confirmer le mot de passe"
          type="password"
          autoComplete="new-password"
          error={errors.confirmPassword?.message}
          {...register("confirmPassword")}
        />
        <Button type="submit" disabled={signUp.isPending}>
          {signUp.isPending && <Loader2Icon className="animate-spin" />}
          Créer mon compte
        </Button>
      </form>
    </AuthCard>
  )
}

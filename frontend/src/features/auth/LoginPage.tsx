import { zodResolver } from "@hookform/resolvers/zod"
import { useMutation } from "@tanstack/react-query"
import { Loader2Icon } from "lucide-react"
import { useForm } from "react-hook-form"
import { Link } from "react-router"

import { AuthCard } from "@/components/auth/AuthCard"
import { FormError } from "@/components/form-error"
import { FormField } from "@/components/form-field"
import { Button } from "@/components/ui/button"
import { useAuthSession } from "@/hooks/use-auth-session"
import { getApiErrorMessage } from "@/lib/api"
import { authApi } from "@/lib/auth-api"
import { type LoginFormValues, loginSchema } from "@/schemas/auth"

export default function LoginPage() {
  const { startSession } = useAuthSession()
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: "", password: "" },
  })

  const login = useMutation({ mutationFn: authApi.login, onSuccess: startSession })

  return (
    <AuthCard
      title="Connexion"
      description="Accédez à votre espace client, agent ou administrateur."
      footer={
        <span>
          Pas encore de compte ?{" "}
          <Link to="/register" className="font-medium text-foreground underline">
            Créer un compte client
          </Link>
        </span>
      }
    >
      <form
        noValidate
        className="grid gap-4"
        onSubmit={handleSubmit((values) => login.mutate(values))}
      >
        <FormError message={login.isError ? getApiErrorMessage(login.error) : null} />
        <FormField
          id="email"
          label="Email"
          type="email"
          autoComplete="email"
          autoFocus
          error={errors.email?.message}
          {...register("email")}
        />
        <FormField
          id="password"
          label="Mot de passe"
          type="password"
          autoComplete="current-password"
          error={errors.password?.message}
          {...register("password")}
        />
        <Button type="submit" disabled={login.isPending}>
          {login.isPending && <Loader2Icon className="animate-spin" />}
          Se connecter
        </Button>
      </form>
    </AuthCard>
  )
}

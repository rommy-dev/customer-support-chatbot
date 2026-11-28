import { zodResolver } from "@hookform/resolvers/zod"
import { ChevronDownIcon, Loader2Icon, UserPlusIcon } from "lucide-react"
import { useState } from "react"
import { Controller, useForm } from "react-hook-form"

import { FormError } from "@/components/form-error"
import { FormField } from "@/components/form-field"
import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { getApiErrorMessage } from "@/lib/api"
import { ROLE_LABEL } from "@/lib/roles"
import { type StaffAccountFormValues, staffAccountSchema } from "@/schemas/auth"

import { useCreateUser } from "./use-users"

const STAFF_ROLES = ["agent", "admin"] as const

/** Bouton « Nouveau compte » et sa fenêtre de création. */
export function NewAccountDialog() {
  const [open, setOpen] = useState(false)
  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger render={<Button variant="inverse" size="lg" />}>
        <UserPlusIcon aria-hidden />
        Nouveau compte
      </DialogTrigger>
      {/* Rendu dans un portail, hors de l'espace admin : `dark` lui redonne le thème sombre. */}
      <DialogContent className="dark max-h-[calc(100svh-2rem)] overflow-y-auto border border-border text-foreground [--ring:var(--ink-foreground)] sm:max-w-md">
        <DialogHeader className="items-center pt-2 text-center">
          <span className="flex size-11 items-center justify-center rounded-full bg-ink-foreground/10" aria-hidden>
            <UserPlusIcon className="size-5" />
          </span>
          <DialogTitle className="text-lg">Nouveau compte</DialogTitle>
          <DialogDescription>
            Créez un conseiller ou un administrateur. Les clients s'inscrivent eux-mêmes.
          </DialogDescription>
        </DialogHeader>
        {/* Démonté à la fermeture : le formulaire repart vide. */}
        <UserForm onClose={() => setOpen(false)} />
      </DialogContent>
    </Dialog>
  )
}

/** Création d'un compte conseiller ou administrateur (seul moyen d'en créer). */
function UserForm({ onClose }: { onClose: () => void }) {
  const create = useCreateUser(onClose)
  const {
    register,
    control,
    handleSubmit,
    formState: { errors },
  } = useForm<StaffAccountFormValues>({
    resolver: zodResolver(staffAccountSchema),
    defaultValues: { name: "", email: "", password: "", role: "agent" },
  })

  return (
    <form noValidate className="grid gap-4" onSubmit={handleSubmit((values) => create.mutate(values))}>
      <div className="empty:hidden">
        <FormError message={create.isError ? getApiErrorMessage(create.error) : null} />
      </div>
      <FormField id="new-name" label="Nom complet" autoComplete="off" autoFocus error={errors.name?.message} {...register("name")} />
      <FormField id="new-email" label="Email" type="email" autoComplete="off" error={errors.email?.message} {...register("email")} />
      <FormField
        id="new-password"
        label="Mot de passe provisoire"
        type="password"
        autoComplete="new-password"
        error={errors.password?.message}
        {...register("password")}
      />
      <Controller
        control={control}
        name="role"
        render={({ field }) => (
          <div className="grid content-start gap-2">
            <span className="text-sm font-medium">Rôle</span>
            <DropdownMenu>
              <DropdownMenuTrigger
                aria-label={`Rôle : ${ROLE_LABEL[field.value]}`}
                render={<Button type="button" variant="ink-outline" className="justify-between" />}
              >
                {ROLE_LABEL[field.value]}
                <ChevronDownIcon aria-hidden />
              </DropdownMenuTrigger>
              <DropdownMenuContent className="dark">
                <DropdownMenuRadioGroup value={field.value} onValueChange={field.onChange}>
                  {STAFF_ROLES.map((role) => (
                    <DropdownMenuRadioItem key={role} value={role} closeOnClick>
                      {ROLE_LABEL[role]}
                    </DropdownMenuRadioItem>
                  ))}
                </DropdownMenuRadioGroup>
              </DropdownMenuContent>
            </DropdownMenu>
          </div>
        )}
      />
      <DialogFooter>
        <DialogClose render={<Button type="button" variant="ink-outline" size="lg" />}>Annuler</DialogClose>
        <Button type="submit" variant="inverse" size="lg" disabled={create.isPending}>
          {create.isPending && <Loader2Icon className="animate-spin" aria-hidden />}
          Créer le compte
        </Button>
      </DialogFooter>
    </form>
  )
}

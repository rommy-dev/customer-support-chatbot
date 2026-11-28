import { EyeIcon, EyeOffIcon } from "lucide-react"
import { type ComponentProps, useState } from "react"

import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { cn } from "@/lib/utils"

interface FormFieldProps extends ComponentProps<typeof Input> {
  id: string
  label: string
  error?: string
}

/**
 * Libellé + champ + message d'erreur, relié par `aria-describedby` pour l'accessibilité.
 * Un champ `type="password"` reçoit en plus le bouton « afficher / masquer ».
 */
export function FormField({ id, label, error, type, className, ...inputProps }: FormFieldProps) {
  const errorId = `${id}-error`
  const [revealed, setRevealed] = useState(false)
  const isPassword = type === "password"
  const ToggleIcon = revealed ? EyeOffIcon : EyeIcon
  return (
    <div className="grid gap-2">
      <Label htmlFor={id}>{label}</Label>
      <div className="relative">
        <Input
          id={id}
          type={isPassword && revealed ? "text" : type}
          className={cn(isPassword && "pr-10", className)}
          aria-invalid={error ? true : undefined}
          aria-describedby={error ? errorId : undefined}
          {...inputProps}
        />
        {isPassword && (
          <button
            type="button"
            className="absolute inset-y-0 right-0 flex w-9 items-center justify-center rounded-lg text-muted-foreground hover:text-foreground"
            aria-label={revealed ? "Masquer le mot de passe" : "Afficher le mot de passe"}
            aria-controls={id}
            onClick={() => setRevealed((value) => !value)}
          >
            <ToggleIcon className="size-4" aria-hidden />
          </button>
        )}
      </div>
      {error && (
        <p id={errorId} className="text-sm text-destructive">
          {error}
        </p>
      )}
    </div>
  )
}

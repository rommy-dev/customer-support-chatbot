/** Erreur globale d'un formulaire (ex. réponse du serveur). Annoncée par les lecteurs d'écran. */
export function FormError({ message }: { message: string | null }) {
  if (!message) return null
  return (
    <p
      role="alert"
      className="rounded-lg border border-destructive/30 bg-destructive/10 px-3 py-2 text-sm whitespace-pre-line text-destructive"
    >
      {message}
    </p>
  )
}

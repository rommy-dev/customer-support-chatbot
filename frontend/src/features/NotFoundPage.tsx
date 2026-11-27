import { Link } from "react-router"

import { Button } from "@/components/ui/button"

export default function NotFoundPage() {
  return (
    <main className="flex min-h-svh flex-col items-center justify-center gap-4 p-4 text-center">
      <h1 className="text-2xl font-semibold">Page introuvable</h1>
      <p className="text-muted-foreground">Cette adresse ne correspond à aucune page.</p>
      {/* nativeButton={false} : Base UI rend ici un lien <a>, pas un <button> */}
      <Button render={<Link to="/" />} nativeButton={false}>
        Retour à l'accueil
      </Button>
    </main>
  )
}

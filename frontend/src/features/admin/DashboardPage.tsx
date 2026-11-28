import { ScrollTextIcon } from "lucide-react"
import { Link } from "react-router"

import { Button } from "@/components/ui/button"

/** Accueil de l'admin, en attendant les statistiques (tâche 3.2). */
export default function DashboardPage() {
  return (
    <div className="flex flex-col items-start gap-8 py-8">
      <span className="flex size-12 items-center justify-center rounded-full border border-ink-border" aria-hidden>
        <ScrollTextIcon className="size-5" />
      </span>
      <div className="flex flex-col gap-3">
        <h1 className="text-[1.875rem] leading-tight font-semibold tracking-[-0.02em]">Tableau de bord</h1>
        <p className="max-w-[34rem] leading-relaxed text-ink-muted">
          Les statistiques arrivent bientôt. En attendant, le journal retrace chaque conversation, événement par
          événement.
        </p>
      </div>
      <Button variant="inverse" size="xl" render={<Link to="/admin/journal" />} nativeButton={false}>
        Ouvrir le journal
      </Button>
    </div>
  )
}

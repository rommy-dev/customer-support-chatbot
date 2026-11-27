import { Link } from "react-router"

import { Wordmark } from "@/components/brand/Wordmark"

export function PublicFooter() {
  return (
    <footer className="bg-ink text-ink-foreground">
      <div className="mx-auto flex max-w-7xl flex-col gap-10 px-4 py-14 sm:px-6 md:flex-row md:items-start md:justify-between lg:px-8">
        <div>
          <Wordmark />
          <p className="mt-3 max-w-xs text-sm leading-relaxed text-ink-muted">
            Boutique en ligne à Madagascar : high-tech, électroménager, maison &amp; déco.
          </p>
        </div>
        <nav aria-label="Pied de page">
          <ul className="grid grid-cols-2 gap-x-12 gap-y-3 text-sm text-ink-muted">
            <li><a href="#accueil" className="hover:text-ink-foreground">Accueil</a></li>
            <li><Link to="/client" className="hover:text-ink-foreground">Assistant IA</Link></li>
            <li><a href="#catalogue" className="hover:text-ink-foreground">Catalogue</a></li>
            <li><Link to="/login" className="hover:text-ink-foreground">Se connecter</Link></li>
            <li><a href="#assistant" className="hover:text-ink-foreground">Service client</a></li>
            <li><Link to="/register" className="hover:text-ink-foreground">Créer un compte</Link></li>
          </ul>
        </nav>
      </div>
      <div className="border-t border-ink-border">
        <p className="mx-auto max-w-7xl px-4 py-6 text-xs text-ink-muted sm:px-6 lg:px-8">
          © {new Date().getFullYear()} Tsenako. Tous droits réservés.
        </p>
      </div>
    </footer>
  )
}

import { LogOutIcon, type LucideIcon } from "lucide-react"
import { Link, NavLink } from "react-router"

import { Wordmark } from "@/components/brand/Wordmark"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { cn } from "@/lib/utils"
import { useAuthSession } from "@/hooks/use-auth-session"
import { ROLE_LABEL } from "@/lib/roles"
import { useAuthStore } from "@/stores/auth-store"

export interface NavItem {
  to: string
  label: string
  icon: LucideIcon
}

interface NavbarProps {
  items: NavItem[]
  /** `ink` : navbar de scène, pour les espaces posés sur l'encre (chat client). */
  tone?: "light" | "ink"
}

/** Barre du haut : marque, liens propres au rôle, utilisateur connecté, déconnexion. */
export function Navbar({ items, tone = "light" }: NavbarProps) {
  const ink = tone === "ink"
  const user = useAuthStore((state) => state.user)
  const { logout } = useAuthSession()

  return (
    <header className={cn("border-b", ink ? "border-ink-border bg-ink text-ink-foreground" : "bg-background")}>
      <div className="mx-auto flex h-14 max-w-6xl items-center gap-4 px-4 sm:gap-6">
        <Link to="/" aria-label="Tsenako, retour à l'accueil">
          <Wordmark className="text-lg" />
        </Link>

        <nav className="flex items-center gap-1">
          {items.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end
              className={({ isActive }) =>
                cn(
                  "flex items-center gap-2 rounded-lg px-3 py-1.5 text-sm transition-colors",
                  ink
                    ? isActive
                      ? "bg-ink-foreground/10 font-medium text-ink-foreground"
                      : "text-ink-muted hover:text-ink-foreground"
                    : isActive
                      ? "bg-muted font-medium text-foreground"
                      : "text-muted-foreground hover:text-foreground",
                )
              }
            >
              <Icon className="size-4" />
              {label}
            </NavLink>
          ))}
        </nav>

        {user && (
          <div className="ml-auto flex items-center gap-3">
            <span className="hidden text-sm sm:inline">{user.name}</span>
            {ink ? (
              <span className="rounded-full border border-ink-border px-2 py-0.5 text-xs font-medium text-ink-muted">
                {ROLE_LABEL[user.role]}
              </span>
            ) : (
              <Badge variant="secondary">{ROLE_LABEL[user.role]}</Badge>
            )}
            <Button
              variant="ghost"
              size="sm"
              onClick={logout}
              aria-label="Déconnexion"
              className={cn(ink && "text-ink-muted hover:bg-ink-foreground/10 hover:text-ink-foreground")}
            >
              <LogOutIcon />
              <span className="hidden sm:inline">Déconnexion</span>
            </Button>
          </div>
        )}
      </div>
    </header>
  )
}

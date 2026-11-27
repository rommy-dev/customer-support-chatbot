import { LogOutIcon, type LucideIcon } from "lucide-react"
import { Link, NavLink } from "react-router"

import { Wordmark } from "@/components/brand/Wordmark"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { useAuthSession } from "@/hooks/use-auth-session"
import { ROLE_LABEL } from "@/lib/roles"
import { useAuthStore } from "@/stores/auth-store"

export interface NavItem {
  to: string
  label: string
  icon: LucideIcon
}

/** Barre du haut : marque, liens propres au rôle, utilisateur connecté, déconnexion. */
export function Navbar({ items }: { items: NavItem[] }) {
  const user = useAuthStore((state) => state.user)
  const { logout } = useAuthSession()

  return (
    <header className="border-b bg-background">
      <div className="mx-auto flex h-14 max-w-6xl items-center gap-6 px-4">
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
                `flex items-center gap-2 rounded-lg px-3 py-1.5 text-sm transition-colors ${
                  isActive
                    ? "bg-muted font-medium text-foreground"
                    : "text-muted-foreground hover:text-foreground"
                }`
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
            <Badge variant="secondary">{ROLE_LABEL[user.role]}</Badge>
            <Button variant="ghost" size="sm" onClick={logout}>
              <LogOutIcon />
              Déconnexion
            </Button>
          </div>
        )}
      </div>
    </header>
  )
}

import { MenuIcon, MessagesSquareIcon, XIcon } from "lucide-react"
import { useEffect, useState } from "react"
import { Link } from "react-router"
import { cn } from "cn"

import { Wordmark } from "@/components/brand/Wordmark"
import { Button } from "@/components/ui/button"
import { useActiveSection } from "@/hooks/use-in-view"
import { ROLE_HOME } from "@/lib/roles"
import { useAuthStore } from "@/stores/auth-store"

// « assistant » est observé pour éteindre « Catalogue » une fois la section passée.
const SECTIONS = ["accueil", "catalogue", "assistant"]

/**
 * Navbar de la landing : transparente sur la scène sombre du hero,
 * pleine (encre) dès que la page défile.
 */
export function PublicNavbar() {
  const user = useAuthStore((state) => state.user)
  const active = useActiveSection(SECTIONS)
  const [scrolled, setScrolled] = useState(false)
  const [open, setOpen] = useState(false)

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 12)
    onScroll()
    window.addEventListener("scroll", onScroll, { passive: true })
    return () => window.removeEventListener("scroll", onScroll)
  }, [])

  const close = () => setOpen(false)

  // Menu mobile ouvert : page figée, Échap pour fermer, fermeture au passage en desktop.
  useEffect(() => {
    if (!open) return
    const previous = document.body.style.overflow
    document.body.style.overflow = "hidden"
    const onKey = (event: KeyboardEvent) => event.key === "Escape" && setOpen(false)
    const desktop = window.matchMedia("(min-width: 768px)")
    const onDesktop = () => desktop.matches && setOpen(false)
    window.addEventListener("keydown", onKey)
    desktop.addEventListener("change", onDesktop)
    return () => {
      document.body.style.overflow = previous
      window.removeEventListener("keydown", onKey)
      desktop.removeEventListener("change", onDesktop)
    }
  }, [open])

  const linkClass = (isActive: boolean) =>
    cn(
      "relative rounded-md px-3 py-2 text-[0.95rem] font-medium transition-colors",
      "after:absolute after:inset-x-3 after:-bottom-0.5 after:h-0.5 after:rounded-full after:bg-ink-foreground after:transition-transform after:duration-300 after:ease-out-expo",
      isActive
        ? "text-ink-foreground after:scale-x-100"
        : "text-ink-muted after:scale-x-0 hover:text-ink-foreground",
    )

  return (
    <header
      className={cn(
        "fixed inset-x-0 top-0 z-50 text-ink-foreground transition-[background-color,box-shadow] duration-300",
        scrolled && !open
          ? "bg-ink shadow-[0_1px_0_var(--ink-border),0_8px_24px_-12px_oklch(0_0_0/0.5)]"
          : "bg-transparent",
      )}
    >
      <nav
        aria-label="Navigation principale"
        className="mx-auto flex h-16 max-w-7xl items-center gap-8 px-4 sm:px-6 lg:px-8"
      >
        <a href="#accueil" onClick={close} aria-label="Tsenako, retour en haut de page">
          <Wordmark />
        </a>

        <div className="hidden items-center gap-1 md:flex">
          <a href="#accueil" className={linkClass(active === "accueil")}>
            Accueil
          </a>
          <a href="#catalogue" className={linkClass(active === "catalogue")}>
            Catalogue
          </a>
          <Link to="/client" className={cn(linkClass(false), "inline-flex items-center gap-1.5")}>
            <MessagesSquareIcon className="size-4" aria-hidden />
            Assistant IA
          </Link>
        </div>

        <div className="ml-auto hidden items-center gap-2 md:flex">
          {user ? (
            <Button variant="accent" render={<Link to={ROLE_HOME[user.role]} />} nativeButton={false} className="h-10 px-4">
              Mon espace
            </Button>
          ) : (
            <>
              <Link
                to="/login"
                className="rounded-md px-3 py-2 text-[0.95rem] font-medium text-ink-muted transition-colors hover:text-ink-foreground"
              >
                Se connecter
              </Link>
              <Button variant="accent" render={<Link to="/register" />} nativeButton={false} className="h-10 px-4">
                Créer un compte
              </Button>
            </>
          )}
        </div>

        <button
          type="button"
          className="ml-auto inline-flex size-10 items-center justify-center rounded-md text-ink-foreground hover:bg-ink-foreground/10 md:hidden"
          aria-expanded={open}
          aria-controls="menu-mobile"
          aria-label={open ? "Fermer le menu" : "Ouvrir le menu"}
          onClick={() => setOpen((value) => !value)}
        >
          {open ? <XIcon className="size-5" /> : <MenuIcon className="size-5" />}
        </button>
      </nav>

      {/* Menu mobile plein écran : voile encre translucide + flou de l'arrière-plan */}
      {open && (
        <div
          id="menu-mobile"
          role="dialog"
          aria-modal="true"
          aria-label="Menu"
          className="fixed inset-0 -z-10 flex flex-col overflow-y-auto bg-ink/70 px-4 pt-24 pb-[max(2rem,env(safe-area-inset-bottom))] backdrop-blur-xl backdrop-saturate-150 animate-in duration-300 ease-out-expo fade-in sm:px-6 md:hidden"
        >
          <ul className="grid gap-1">
            {[
              { href: "#accueil", label: "Accueil" },
              { href: "#catalogue", label: "Catalogue" },
            ].map((item, index) => (
              <li
                key={item.href}
                className="animate-in duration-500 ease-out-expo fade-in slide-in-from-bottom-3 fill-mode-both"
                style={{ animationDelay: `${60 + index * 50}ms` }}
              >
                <a
                  href={item.href}
                  onClick={close}
                  className="block py-3 font-heading text-xl font-semibold tracking-[-0.03em] border-b border-ink-border"
                >
                  {item.label}
                </a>
              </li>
            ))}
            <li
              className="animate-in duration-500 ease-out-expo fade-in slide-in-from-bottom-3 fill-mode-both"
              style={{ animationDelay: "160ms" }}
            >
              <Link
                to="/client"
                onClick={close}
                className="flex items-center gap-3 py-3 font-heading text-xl font-semibold tracking-[-0.03em] border-b border-ink-border"
              >
                Assistant IA
                <MessagesSquareIcon className="size-5 text-ink-muted" aria-hidden />
              </Link>
            </li>
          </ul>

          <div
            className="mt-auto grid gap-3 pt-10 animate-in duration-500 ease-out-expo fade-in slide-in-from-bottom-3 fill-mode-both"
            style={{ animationDelay: "220ms" }}
          >
            {user ? (
              <Button variant="accent" size="xl" render={<Link to={ROLE_HOME[user.role]} />} nativeButton={false}>
                Mon espace
              </Button>
            ) : (
              <>
                <Button variant="accent" size="xl" render={<Link to="/register" />} nativeButton={false}>
                  Créer un compte
                </Button>
                <Button variant="ink-outline" size="xl" render={<Link to="/login" />} nativeButton={false}>
                  Se connecter
                </Button>
              </>
            )}
          </div>
        </div>
      )}
    </header>
  )
}

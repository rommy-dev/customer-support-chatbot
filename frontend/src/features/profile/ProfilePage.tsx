import { BadgeCheckIcon, CalendarDaysIcon, HeadsetIcon, MailIcon, ShieldIcon, type LucideIcon } from "lucide-react"
import type { ReactNode } from "react"

import { ROLE_LABEL } from "@/lib/roles"
import { initials } from "@/lib/utils"
import { useAuthStore } from "@/stores/auth-store"
import type { User } from "@/types/user"

const dateFormat = new Intl.DateTimeFormat("fr-FR", { dateStyle: "long" })

const CARD = "rounded-xl border border-ink-border bg-ink-raised p-5"

function IntroItem({ icon: Icon, children }: { icon: LucideIcon; children: ReactNode }) {
  return (
    <li className="flex items-start gap-3">
      <Icon className="mt-0.5 size-4 shrink-0 text-ink-muted" aria-hidden />
      <span className="min-w-0 break-words">{children}</span>
    </li>
  )
}

function Field({ label, value }: { label: string; value: string }) {
  return (
    <div className="grid gap-1 py-3 sm:grid-cols-[11rem_1fr] sm:gap-4">
      <dt className="text-sm text-ink-muted">{label}</dt>
      <dd className="min-w-0 text-sm font-medium break-words">{value}</dd>
    </div>
  )
}

/** Couverture, avatar à cheval dessus, puis « Intro » et « À propos » : lecture seule. */
function ProfileContent({ user }: { user: User }) {
  const memberSince = dateFormat.format(new Date(user.created_at))
  const accountStatus = user.is_active ? "Actif" : "Désactivé"
  const availability = user.is_available ? "Disponible" : "Indisponible"

  return (
    <div className="mx-auto flex w-full max-w-4xl flex-col gap-4">
      <header className="overflow-hidden rounded-xl border border-ink-border bg-ink-raised">
        <div
          className="h-32 bg-ink bg-[radial-gradient(60%_140%_at_70%_0%,oklch(0.65_0.01_260/0.55),transparent_70%)] sm:h-48"
          aria-hidden
        />
        <div className="flex flex-col items-center gap-3 px-5 pb-5 text-center sm:flex-row sm:items-end sm:gap-5 sm:text-left">
          <span
            className="relative -mt-14 flex size-28 shrink-0 items-center justify-center rounded-full border-4 border-ink-raised bg-ink-foreground text-3xl font-semibold text-ink sm:-mt-12 sm:size-36 sm:text-4xl"
            aria-hidden
          >
            {initials(user.name)}
          </span>
          <div className="min-w-0 sm:pb-3">
            <h1 className="text-[1.875rem] leading-tight font-semibold tracking-[-0.02em] break-words">{user.name}</h1>
            <p className="text-ink-muted">{ROLE_LABEL[user.role]} · Tsenako</p>
          </div>
        </div>
      </header>

      <div className="grid items-start gap-4 lg:grid-cols-[2fr_3fr]">
        <section className={CARD} aria-labelledby="profile-intro">
          <h2 id="profile-intro" className="mb-4 text-lg font-semibold">Intro</h2>
          <ul className="flex flex-col gap-3 text-sm">
            <IntroItem icon={ShieldIcon}>{ROLE_LABEL[user.role]}</IntroItem>
            <IntroItem icon={MailIcon}>{user.email}</IntroItem>
            <IntroItem icon={CalendarDaysIcon}>Membre depuis le {memberSince}</IntroItem>
            <IntroItem icon={BadgeCheckIcon}>Compte {accountStatus.toLowerCase()}</IntroItem>
            {user.role === "agent" && <IntroItem icon={HeadsetIcon}>{availability}</IntroItem>}
          </ul>
        </section>

        <section className={CARD} aria-labelledby="profile-about">
          <h2 id="profile-about" className="mb-1 text-lg font-semibold">À propos</h2>
          <dl className="divide-y divide-ink-border">
            <Field label="Nom complet" value={user.name} />
            <Field label="Adresse email" value={user.email} />
            <Field label="Rôle" value={ROLE_LABEL[user.role]} />
            <Field label="Statut du compte" value={accountStatus} />
            {user.role === "agent" && <Field label="Disponibilité" value={availability} />}
            <Field label="Date d'inscription" value={memberSince} />
          </dl>
        </section>
      </div>
    </div>
  )
}

/**
 * Profil de l'utilisateur connecté. Les espaces client et agent n'ont ni bandeau ni zone de
 * défilement dans leur layout : ils passent leur menu mobile et la page les fournit.
 * L'admin ne passe rien, son layout s'en charge déjà.
 */
export default function ProfilePage({ mobileMenu }: { mobileMenu?: ReactNode }) {
  const user = useAuthStore((state) => state.user)

  if (!user) return null
  if (!mobileMenu) return <ProfileContent user={user} />

  return (
    <>
      <div className="flex items-center justify-between gap-3 border-b border-ink-border px-4 py-3 md:hidden">
        <p className="font-semibold">Mon profil</p>
        {mobileMenu}
      </div>
      <div className="min-h-0 flex-1 overflow-y-auto px-4 py-6 sm:px-6 md:py-10">
        <ProfileContent user={user} />
      </div>
    </>
  )
}

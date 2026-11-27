import { CheckIcon, HeadsetIcon, MessagesSquareIcon } from "lucide-react"
import { type ReactNode, useState } from "react"
import { cn } from "cn"

import type { Speaker } from "@/features/client/conversation-model"
import type { ConnectionStatus } from "@/lib/ws"

const CONNECTION_LABEL: Record<ConnectionStatus, string> = {
  open: "En direct",
  connecting: "Connexion…",
  closed: "Reconnexion…",
}

function initials(name: string): string {
  const parts = name.trim().split(/\s+/)
  return ((parts[0]?.[0] ?? "") + (parts.at(-1)?.[0] ?? "")).toUpperCase()
}

function SpeakerAvatar({ speaker }: { speaker: Speaker }) {
  const base = "flex size-10 shrink-0 items-center justify-center rounded-full"
  if (speaker.kind === "agent") {
    return (
      <span className={cn(base, "bg-ink-foreground text-sm font-semibold text-ink")} aria-hidden>
        {initials(speaker.title)}
      </span>
    )
  }
  if (speaker.kind === "waiting") {
    return (
      <span className={cn(base, "border border-ink-border text-ink-foreground")} aria-hidden>
        <HeadsetIcon className="size-4.5" />
      </span>
    )
  }
  if (speaker.kind === "ended") {
    return (
      <span className={cn(base, "border border-ink-border text-ink-muted")} aria-hidden>
        <CheckIcon className="size-4.5" />
      </span>
    )
  }
  return (
    <span className={cn(base, "bg-ink-foreground text-ink")} aria-hidden>
      <MessagesSquareIcon className="size-4.5" />
    </span>
  )
}

/** Bandeau d'état : qui répond au client, et l'état de la connexion temps réel. */
export function StatusBanner({
  speaker,
  connection,
  leading,
  action,
}: {
  speaker: Speaker
  connection: ConnectionStatus
  /** Élément placé avant l'avatar (bouton du menu sur mobile). */
  leading?: ReactNode
  /** Action placée avant la pastille de connexion (bouton « Terminer »). */
  action?: ReactNode
}) {
  const key = `${speaker.kind}-${speaker.title}`
  // Visible d'emblée au chargement ; le fondu ne marque que les passages de main.
  const [firstKey] = useState(key)
  return (
    <div className="border-b border-ink-border">
      <div className="mx-auto flex max-w-[44rem] items-center gap-3 px-4 py-3 sm:px-6">
        {leading}
        {/* La clé relance le fondu à chaque changement de personne : le passage de main se voit. */}
        <div
          key={key}
          className={cn(
            "flex min-w-0 flex-1 items-center gap-3",
            key !== firstKey && "animate-in duration-300 ease-out-expo fade-in",
          )}
          role="status"
          aria-live="polite"
        >
          <SpeakerAvatar speaker={speaker} />
          <div className="min-w-0">
            <p className="truncate font-semibold">{speaker.title}</p>
            <p className="truncate text-xs text-ink-muted">{speaker.subtitle}</p>
          </div>
        </div>
        {action}
        <span
          className="flex shrink-0 items-center gap-1.5 rounded-full border border-ink-border px-2 py-1 text-xs text-ink-muted sm:px-2.5"
          title={connection === "open" ? "Les réponses arrivent en temps réel" : "Connexion temps réel interrompue"}
        >
          <span
            className={cn(
              "size-1.5 rounded-full",
              connection === "open" ? "bg-ink-foreground" : "animate-pulse bg-ink-muted",
            )}
            aria-hidden
          />
          {/* Sur mobile, la pastille seule suffit : le libellé reste lu par les lecteurs d'écran. */}
          <span className="sr-only sm:not-sr-only">{CONNECTION_LABEL[connection]}</span>
        </span>
      </div>
    </div>
  )
}

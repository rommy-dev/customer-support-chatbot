import { cn } from "cn"

import type { MessageSender } from "@/types/conversation"

const SPEAKER_SR: Record<MessageSender, string> = {
  client: "Vous",
  bot: "Assistant",
  agent: "Conseiller",
  system: "Information",
}

interface MessageBubbleProps {
  sender: MessageSender
  text: string
  /** Nom affiché au-dessus du premier message d'une suite (assistant ou conseiller). */
  label?: string | null
  time?: string | null
  pending?: boolean
}

/** Bulle de conversation : le client à droite, l'assistant et le conseiller à gauche. */
export function MessageBubble({ sender, text, label, time, pending }: MessageBubbleProps) {
  const mine = sender === "client"
  return (
    <div className={cn("flex flex-col gap-1", mine ? "items-end" : "items-start")}>
      {label && <p className="px-1 text-xs font-medium text-ink-muted">{label}</p>}
      <p
        className={cn(
          "max-w-[85%] rounded-2xl px-4 py-2.5 text-[0.93rem] leading-snug break-words whitespace-pre-wrap",
          mine
            ? "rounded-br-md bg-ink-foreground text-ink"
            : "rounded-bl-md bg-ink-foreground/9 text-ink-foreground",
          pending && "opacity-70",
        )}
      >
        <span className="sr-only">{label ?? SPEAKER_SR[sender]} : </span>
        {text}
      </p>
      {(time || pending) && (
        <p className="px-1 text-[0.7rem] text-ink-muted tabular-nums">{pending ? "Envoi…" : time}</p>
      )}
    </div>
  )
}

/** Trois points pulsés : l'assistant ou le conseiller prépare sa réponse. */
export function TypingBubble({ label }: { label: string }) {
  return (
    <div className="flex flex-col items-start gap-1">
      <p className="sr-only" role="status">
        {label} écrit…
      </p>
      <span aria-hidden className="flex gap-1 rounded-2xl rounded-bl-md bg-ink-foreground/9 px-4 py-3.5">
        {[0, 1, 2].map((dot) => (
          <span
            key={dot}
            className="size-1.5 animate-pulse rounded-full bg-ink-muted"
            style={{ animationDelay: `${dot * 160}ms` }}
          />
        ))}
      </span>
    </div>
  )
}

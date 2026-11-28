import type { QuickReply } from "@/types/conversation"

interface QuickRepliesProps {
  replies: QuickReply[]
  onPick: (reply: QuickReply) => void
  disabled?: boolean
}

/** Réponses rapides proposées par l'assistant : un clic envoie le thème choisi. */
export function QuickReplies({ replies, onPick, disabled }: QuickRepliesProps) {
  if (replies.length === 0) return null
  return (
    <ul className="flex max-w-[92%] flex-wrap gap-1.5" aria-label="Réponses proposées">
      {replies.map((reply) => (
        <li key={reply.payload}>
          <button
            type="button"
            disabled={disabled}
            onClick={() => onPick(reply)}
            className="h-9 rounded-full border border-ink-border px-4 text-sm font-medium text-ink-foreground transition-colors duration-200 hover:border-ink-foreground/40 hover:bg-ink-foreground/8 focus-visible:border-ink-foreground/60 disabled:pointer-events-none disabled:opacity-50"
          >
            {reply.title}
          </button>
        </li>
      ))}
    </ul>
  )
}

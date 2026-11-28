import { CheckIcon, HeadsetIcon, InfoIcon } from "lucide-react"
import { useEffect, useLayoutEffect, useMemo, useRef, useState } from "react"
import { cn } from "cn"

import { MessageBubble, TypingBubble, type Viewer } from "@/components/chat/MessageBubble"
import { QuickReplies } from "@/components/chat/QuickReplies"
import {
  type TimelineItem,
  buildTimeline,
  currentQuickReplies,
  firstName,
  formatTime,
} from "@/features/client/conversation-model"
import type { ConversationDetail, QuickReply } from "@/types/conversation"

const EVENT_ICON = { headset: HeadsetIcon, info: InfoIcon, check: CheckIcon } as const

/** Distance au bas (px) en dessous de laquelle on suit les nouveaux messages. */
const STICK_TO_BOTTOM_PX = 120

interface ChatWindowProps {
  conversation: ConversationDetail
  pendingText: string | null
  botThinking: boolean
  /** L'autre partie écrit (le conseiller côté client, le client côté agent). */
  agentTyping: boolean
  onQuickReply?: (reply: QuickReply) => void
  /** Point de vue : `agent` met les messages du conseiller à droite et masque les réponses rapides. */
  viewer?: Viewer
}

function itemKey(item: TimelineItem): string {
  return item.kind === "message" ? `m-${item.message.id}` : item.id
}

function EventLine({ item }: { item: Extract<TimelineItem, { kind: "event" }> }) {
  const Icon = EVENT_ICON[item.icon]
  if (item.icon === "info") {
    // Message système (ex. assistant indisponible) : une phrase complète, lue comme un encadré.
    return (
      <p className="mr-auto flex max-w-[85%] items-start gap-2 rounded-xl border border-ink-border px-4 py-3 text-left text-sm leading-snug text-ink-foreground">
        <Icon className="mt-0.5 size-4 shrink-0" aria-hidden />
        {item.text}
      </p>
    )
  }
  return (
    <p className="mx-auto flex max-w-[85%] items-center justify-center gap-2 py-1 text-center text-xs font-medium text-ink-foreground">
      <Icon className="size-3.5 shrink-0" aria-hidden />
      {item.text}
    </p>
  )
}

/** Fil de la conversation, ancré en bas, avec les réponses rapides du dernier message. */
export function ChatWindow({
  conversation,
  pendingText,
  botThinking,
  agentTyping,
  onQuickReply,
  viewer = "client",
}: ChatWindowProps) {
  const timeline = useMemo(() => buildTimeline(conversation, viewer), [conversation, viewer])
  // Ce qui est déjà là au chargement s'affiche sans animation ; seul le nouveau entre en fondu.
  const [initialKeys] = useState(() => new Set(timeline.map(itemKey)))
  const quickReplies = pendingText || viewer === "agent" || !onQuickReply ? [] : currentQuickReplies(conversation)
  const scrollRef = useRef<HTMLDivElement>(null)
  const stickToBottom = useRef(true)

  // Arrivée sur la page : on montre la fin de la conversation.
  useLayoutEffect(() => {
    const el = scrollRef.current
    if (el) el.scrollTop = el.scrollHeight
  }, [])

  // La zone change de hauteur (panneau d'évaluation, clavier mobile) : on reste en bas.
  useEffect(() => {
    const el = scrollRef.current
    if (!el || typeof ResizeObserver === "undefined") return
    const observer = new ResizeObserver(() => {
      if (stickToBottom.current) el.scrollTop = el.scrollHeight
    })
    observer.observe(el)
    return () => observer.disconnect()
  }, [])

  // Nouveau contenu : on suit, sauf si le client est remonté lire l'historique.
  useEffect(() => {
    const el = scrollRef.current
    if (el && stickToBottom.current) el.scrollTo({ top: el.scrollHeight, behavior: "smooth" })
  }, [timeline.length, pendingText, botThinking, agentTyping])

  const typingLabel =
    viewer === "agent"
      ? firstName(conversation.client.name)
      : conversation.agent
        ? firstName(conversation.agent.name)
        : "Le conseiller"

  return (
    <div
      ref={scrollRef}
      onScroll={(event) => {
        const el = event.currentTarget
        stickToBottom.current = el.scrollHeight - el.scrollTop - el.clientHeight < STICK_TO_BOTTOM_PX
      }}
      className="relative min-h-0 flex-1 overflow-y-auto overscroll-contain [mask-image:linear-gradient(to_bottom,transparent,black_1.5rem)] [scrollbar-width:none]"
    >
      <div role="log" aria-label="Conversation avec le service client" className="flex min-h-full flex-col">
        <ol className="mx-auto flex w-full max-w-[44rem] flex-1 flex-col gap-3 px-4 py-6 sm:px-6">
          {timeline.map((item, index) => (
            <li
              key={itemKey(item)}
              className={cn(
                index === 0 && "mt-auto",
                !initialKeys.has(itemKey(item)) &&
                  "animate-in duration-500 ease-out-expo fade-in slide-in-from-bottom-2",
              )}
            >
              {item.kind === "event" ? (
                <EventLine item={item} />
              ) : (
                <MessageBubble
                  sender={item.message.sender}
                  text={item.text}
                  label={item.label}
                  time={item.showTime ? formatTime(item.message.created_at) : null}
                  viewer={viewer}
                />
              )}
            </li>
          ))}

          {timeline.length === 0 && !pendingText && viewer === "client" && (
            <li className="mt-auto">
              <MessageBubble
                sender="bot"
                text="Bonjour, je suis l'assistant Tsenako. Posez votre question : livraison, commande, retour, paiement, compte ou horaires."
              />
            </li>
          )}

          {quickReplies.length > 0 && (
            <li>
              <QuickReplies replies={quickReplies} onPick={(reply) => onQuickReply?.(reply)} />
            </li>
          )}

          {pendingText && (
            <li className={cn(timeline.length === 0 && "mt-auto")}>
              <MessageBubble
                sender={viewer === "agent" ? "agent" : "client"}
                text={pendingText}
                pending
                viewer={viewer}
              />
            </li>
          )}
          {botThinking && (
            <li>
              <TypingBubble label="L'assistant" />
            </li>
          )}
          {agentTyping && !botThinking && (
            <li>
              <TypingBubble label={typingLabel} />
            </li>
          )}
        </ol>
      </div>
    </div>
  )
}

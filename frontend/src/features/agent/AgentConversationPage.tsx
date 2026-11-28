import { CheckCheckIcon, HeadsetIcon, RotateCwIcon } from "lucide-react"
import { useState } from "react"
import { useParams } from "react-router"

import { ChatWindow } from "@/components/chat/ChatWindow"
import { Composer } from "@/components/chat/Composer"
import { ConfirmDialog } from "@/components/chat/ConfirmDialog"
import { StatusBanner } from "@/components/chat/StatusBanner"
import { Button } from "@/components/ui/button"
import { firstName } from "@/features/client/conversation-model"
import { getApiErrorMessage } from "@/lib/api"
import { useAuthStore } from "@/stores/auth-store"
import type { ConversationDetail } from "@/types/conversation"

import { AgentNavDrawer } from "./AgentNav"
import { clientSpeaker, elapsed, reasonLabel } from "./agent-model"
import { useAgentConversation } from "./use-agent"

/** Clôturer : le conseiller confirme avant de mettre fin à la conversation. */
function CloseButton({ onConfirm, pending, clientName }: { onConfirm: () => void; pending: boolean; clientName: string }) {
  const [open, setOpen] = useState(false)
  return (
    <>
      <Button
        variant="ink-outline"
        size="sm"
        className="size-8 shrink-0 px-0 sm:w-auto sm:px-2.5"
        disabled={pending}
        aria-label="Clôturer la conversation"
        onClick={() => setOpen(true)}
      >
        <CheckCheckIcon aria-hidden />
        <span className="hidden sm:inline">Clôturer</span>
      </Button>
      <ConfirmDialog
        open={open}
        onOpenChange={setOpen}
        title="Clôturer la conversation ?"
        description={`${clientName} ne pourra plus écrire ici ; il pourra noter l'échange.`}
        confirmLabel="Clôturer"
        pending={pending}
        onConfirm={onConfirm}
      />
    </>
  )
}

/** Bas de page quand le conseiller ne peut pas (encore) répondre : prise en charge ou état final. */
function Footer({
  conversation,
  canTake,
  waitingSince,
  reason,
  onTake,
  taking,
}: {
  conversation: ConversationDetail
  canTake: boolean
  waitingSince: string | null
  reason: string | null
  onTake: () => void
  taking: boolean
}) {
  let text = "Cette conversation est terminée."
  if (conversation.state === "EN_ATTENTE_AGENT") {
    const parts = [reason ? reasonLabel(reason) : null, waitingSince ? `en attente depuis ${elapsed(waitingSince)}` : null]
    text = parts.filter(Boolean).join(" · ") || "En attente d'un conseiller."
  } else if (conversation.state === "EN_COURS_AGENT") {
    text = `${conversation.agent?.name ?? "Un autre conseiller"} s'occupe de cette conversation.`
  } else if (conversation.state === "NOUVELLE" || conversation.state === "EN_COURS_BOT" || conversation.state === "CLARIFICATION") {
    text = "L'assistant répond encore à ce client."
  }

  return (
    <div className="border-t border-ink-border">
      <div className="mx-auto flex max-w-[44rem] flex-col gap-4 px-4 py-5 sm:flex-row sm:items-center sm:justify-between sm:px-6">
        <p className="text-sm text-ink-muted first-letter:uppercase">{text}</p>
        {canTake && (
          <Button variant="accent" size="xl" onClick={onTake} disabled={taking} className="shrink-0">
            <HeadsetIcon aria-hidden />
            {taking ? "Prise en charge…" : "Prendre en charge"}
          </Button>
        )}
      </div>
    </div>
  )
}

export default function AgentConversationPage() {
  const { conversationId } = useParams()
  const id = Number(conversationId)
  const me = useAuthStore((state) => state.user)
  const chat = useAgentConversation(id)
  const { conversation } = chat

  if (chat.loadError && !conversation) {
    return (
      <div className="mx-auto flex max-w-md flex-1 flex-col items-center justify-center gap-4 px-6 text-center">
        <p className="text-lg font-semibold">Impossible d'ouvrir cette conversation</p>
        <p className="text-sm text-ink-muted">{getApiErrorMessage(chat.loadError)}</p>
        <Button variant="inverse" size="xl" onClick={chat.retryLoad}>
          <RotateCwIcon aria-hidden />
          Réessayer
        </Button>
      </div>
    )
  }

  if (!conversation) {
    return (
      <div className="flex flex-1 flex-col" aria-busy>
        <p className="sr-only">Chargement de la conversation…</p>
        <div className="mx-auto flex w-full max-w-[44rem] flex-1 flex-col justify-end gap-3 px-4 py-6 sm:px-6">
          {["w-3/5", "w-2/5 self-end", "w-1/2"].map((width) => (
            <span key={width} className={`h-11 animate-pulse rounded-2xl bg-ink-foreground/9 ${width}`} />
          ))}
        </div>
      </div>
    )
  }

  const canTake = conversation.state === "EN_ATTENTE_AGENT"

  return (
    <>
      <h1 className="sr-only">Conversation avec {conversation.client.name}</h1>
      <StatusBanner
        speaker={clientSpeaker(conversation, me?.id)}
        connection={chat.connection}
        leading={<AgentNavDrawer />}
        action={
          chat.mine ? (
            <CloseButton
              onConfirm={chat.close}
              pending={chat.closing}
              clientName={firstName(conversation.client.name)}
            />
          ) : null
        }
      />
      <ChatWindow
        key={`agent-chat-${conversation.id}`}
        conversation={conversation}
        pendingText={chat.pendingText}
        botThinking={false}
        agentTyping={chat.clientTyping}
        viewer="agent"
      />
      {chat.mine ? (
        <Composer
          key={`agent-composer-${conversation.id}`}
          placeholder={`Répondre à ${firstName(conversation.client.name)}…`}
          sending={chat.pendingText !== null}
          onSend={chat.send}
          onTyping={chat.notifyTyping}
        />
      ) : (
        <Footer
          key={`agent-footer-${conversation.id}`}
          conversation={conversation}
          canTake={canTake}
          waitingSince={chat.escalation?.created_at ?? null}
          reason={chat.escalation?.reason ?? null}
          onTake={chat.take}
          taking={chat.taking}
        />
      )}
    </>
  )
}

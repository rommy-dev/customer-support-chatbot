import { RotateCwIcon } from "lucide-react"

import { ChatWindow } from "@/components/chat/ChatWindow"
import { Composer } from "@/components/chat/Composer"
import { ConversationEnd } from "@/components/chat/ConversationEnd"
import { StatusBanner } from "@/components/chat/StatusBanner"
import { Button } from "@/components/ui/button"
import { getApiErrorMessage } from "@/lib/api"

import { ClientNavDrawer } from "./ClientNav"
import { ENDED_STATES, firstName, speakerFor } from "./conversation-model"
import { useClientConversation } from "./use-client-conversation"

function placeholderFor(state: string, agentName: string | null): string {
  if (state === "EN_COURS_AGENT") return agentName ? `Répondre à ${agentName}…` : "Répondre au conseiller…"
  if (state === "EN_ATTENTE_AGENT") return "Écrivez au conseiller, il lira tout…"
  return "Écrivez votre question…"
}

function LoadingState() {
  return (
    <div className="mx-auto flex w-full max-w-[44rem] flex-1 flex-col justify-end gap-3 px-4 py-6 sm:px-6" aria-busy>
      <p className="sr-only">Chargement de votre conversation…</p>
      {["w-3/5", "w-2/5 self-end", "w-1/2"].map((width) => (
        <span key={width} className={`h-11 animate-pulse rounded-2xl bg-ink-foreground/9 ${width}`} />
      ))}
    </div>
  )
}

export default function ClientChatPage() {
  const chat = useClientConversation()
  const { conversation } = chat

  if (chat.loadError && !conversation) {
    return (
      <div className="mx-auto flex max-w-md flex-1 flex-col items-center justify-center gap-4 px-6 text-center">
        <p className="text-lg font-semibold">Impossible d'ouvrir la conversation</p>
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
      <>
        <StatusBanner speaker={speakerFor({ state: "NOUVELLE", agent: null })} connection={chat.connection} leading={<ClientNavDrawer />} />
        <LoadingState />
      </>
    )
  }

  const ended = ENDED_STATES.includes(conversation.state)
  const agentName = conversation.agent ? firstName(conversation.agent.name) : null

  return (
    <>
      <h1 className="sr-only">Assistance Tsenako</h1>
      <StatusBanner speaker={speakerFor(conversation)} connection={chat.connection} leading={<ClientNavDrawer />} />
      <ChatWindow
        key={`chat-${conversation.id}`}
        conversation={conversation}
        pendingText={chat.pendingText}
        botThinking={chat.botThinking}
        agentTyping={chat.agentTyping}
        onQuickReply={(reply) => chat.send(reply.payload)}
      />
      {ended ? (
        <ConversationEnd
          key={`end-${conversation.id}`}
          state={conversation.state}
          satisfaction={conversation.satisfaction}
          onRate={chat.submitFeedback}
          rating={chat.feedbackPending}
          onNew={chat.startNew}
          starting={chat.startingNew}
        />
      ) : (
        <Composer
          placeholder={placeholderFor(conversation.state, agentName)}
          sending={chat.pendingText !== null}
          onSend={chat.send}
          onTyping={chat.notifyTyping}
        />
      )}
    </>
  )
}

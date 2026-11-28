import { fireEvent, render, screen } from "@testing-library/react"
import { describe, expect, it, vi } from "vitest"

import { ChatWindow } from "@/components/chat/ChatWindow"
import { Composer } from "@/components/chat/Composer"
import { ConversationEnd } from "@/components/chat/ConversationEnd"
import { StatusBanner } from "@/components/chat/StatusBanner"
import { speakerFor } from "@/features/client/conversation-model"
import type { ConversationDetail } from "@/types/conversation"

const conversation: ConversationDetail = {
  id: 1,
  state: "NOUVELLE",
  is_active: true,
  fallback_count: 0,
  satisfaction: null,
  client: { id: 7, name: "Rova Rakoto", role: "client" },
  agent: null,
  started_at: "2026-11-29T10:00:00+03:00",
  last_activity_at: "2026-11-29T10:00:00+03:00",
  ended_at: null,
  messages: [
    {
      id: 1,
      conversation_id: 1,
      sender: "bot",
      content: "Bonjour, je suis l'assistant Tsenako.",
      intent: null,
      confidence: null,
      buttons: [{ title: "Livraison", payload: '/ask_faq{"faq_topic": "livraison"}' }],
      created_at: "2026-11-29T10:00:00+03:00",
    },
  ],
}

describe("ChatWindow", () => {
  it("affiche le fil et envoie le payload du bouton choisi", () => {
    const onQuickReply = vi.fn()
    render(
      <ChatWindow
        conversation={conversation}
        pendingText={null}
        botThinking={false}
        agentTyping={false}
        onQuickReply={onQuickReply}
      />,
    )

    expect(screen.getByRole("log")).toHaveTextContent("Bonjour, je suis l'assistant Tsenako.")
    fireEvent.click(screen.getByRole("button", { name: "Livraison" }))
    expect(onQuickReply).toHaveBeenCalledWith({ title: "Livraison", payload: '/ask_faq{"faq_topic": "livraison"}' })
  })

  it("montre le message en cours d'envoi et l'assistant qui écrit, sans les boutons", () => {
    render(
      <ChatWindow
        conversation={conversation}
        pendingText="Où est ma commande ?"
        botThinking
        agentTyping={false}
        onQuickReply={vi.fn()}
      />,
    )

    expect(screen.getByText("Où est ma commande ?")).toBeInTheDocument()
    expect(screen.getByText("Envoi…")).toBeInTheDocument()
    expect(screen.getByText("L'assistant écrit…")).toBeInTheDocument()
    expect(screen.queryByRole("button", { name: "Livraison" })).not.toBeInTheDocument()
  })
})

describe("StatusBanner", () => {
  it("annonce qui répond et l'état de la connexion", () => {
    render(
      <StatusBanner
        speaker={speakerFor({ state: "EN_ATTENTE_AGENT", agent: null })}
        connection="closed"
      />,
    )
    expect(screen.getByRole("status")).toHaveTextContent("En attente d'un conseiller")
    expect(screen.getByText("Reconnexion…")).toBeInTheDocument()
  })
})

describe("Composer", () => {
  it("envoie avec Entrée, garde Maj + Entrée pour la ligne suivante, puis se vide", () => {
    const onSend = vi.fn()
    render(<Composer placeholder="Écrivez votre question…" onSend={onSend} />)
    const field = screen.getByLabelText("Votre message")

    fireEvent.change(field, { target: { value: "  Bonjour  " } })
    fireEvent.keyDown(field, { key: "Enter", shiftKey: true })
    expect(onSend).not.toHaveBeenCalled()

    fireEvent.keyDown(field, { key: "Enter" })
    expect(onSend).toHaveBeenCalledWith("Bonjour")
    expect(field).toHaveValue("")
  })

  it("n'envoie pas un message vide ni pendant un envoi", () => {
    const onSend = vi.fn()
    const { rerender } = render(<Composer placeholder="…" onSend={onSend} />)
    expect(screen.getByRole("button", { name: "Envoyer le message" })).toBeDisabled()

    rerender(<Composer placeholder="…" onSend={onSend} sending />)
    fireEvent.change(screen.getByLabelText("Votre message"), { target: { value: "Encore" } })
    fireEvent.keyDown(screen.getByLabelText("Votre message"), { key: "Enter" })
    expect(onSend).not.toHaveBeenCalled()
  })
})

describe("ConversationEnd", () => {
  it("demande une note avant d'envoyer l'avis", () => {
    const onRate = vi.fn()
    render(
      <ConversationEnd state="RESOLUE" satisfaction={null} onRate={onRate} rating={false} onNew={vi.fn()} starting={false} />,
    )

    fireEvent.click(screen.getByRole("button", { name: "Envoyer mon avis" }))
    expect(screen.getByRole("alert")).toHaveTextContent("Choisissez d'abord une note de 1 à 5.")
    expect(onRate).not.toHaveBeenCalled()

    fireEvent.click(screen.getByLabelText("4 sur 5"))
    fireEvent.click(screen.getByRole("button", { name: "Envoyer mon avis" }))
    expect(onRate).toHaveBeenCalledWith(4)
  })

  it("propose une nouvelle conversation une fois terminée", () => {
    const onNew = vi.fn()
    render(
      <ConversationEnd state="FERMEE" satisfaction={5} onRate={vi.fn()} rating={false} onNew={onNew} starting={false} />,
    )

    expect(screen.getByText("Merci pour votre avis (5/5). Une autre question ?")).toBeInTheDocument()
    fireEvent.click(screen.getByRole("button", { name: "Nouvelle conversation" }))
    expect(onNew).toHaveBeenCalled()
  })
})

describe("ChatWindow côté agent", () => {
  it("met les messages du conseiller à droite, nomme le client et masque les réponses rapides", () => {
    const agentView: ConversationDetail = {
      ...conversation,
      state: "EN_COURS_AGENT",
      agent: { id: 2, name: "Fanja Rakotomalala", role: "agent" },
      messages: [
        ...conversation.messages,
        { ...conversation.messages[0], id: 2, sender: "client", content: "Colis cassé", buttons: [] },
        { ...conversation.messages[0], id: 3, sender: "agent", content: "Je regarde.", buttons: [] },
      ],
    }
    render(<ChatWindow conversation={agentView} pendingText={null} botThinking={false} agentTyping viewer="agent" />)

    expect(screen.queryByRole("button", { name: "Livraison" })).not.toBeInTheDocument()
    expect(screen.getByText("Rova")).toBeInTheDocument() // libellé du client
    const agentBubble = screen.getByText("Je regarde.").parentElement
    expect(agentBubble).toHaveClass("items-end")
    expect(screen.getByText("Rova écrit…")).toBeInTheDocument()
  })
})

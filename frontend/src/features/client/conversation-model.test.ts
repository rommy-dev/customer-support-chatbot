import { describe, expect, it } from "vitest"

import type { ConversationDetail, Message, WsEnvelope } from "@/types/conversation"

import {
  REQUEST_HUMAN,
  applyRealtimeEvent,
  buildTimeline,
  currentQuickReplies,
  mergeMessages,
  speakerFor,
} from "./conversation-model"

const GREETING_BUTTONS = [
  { title: "Livraison", payload: '/ask_faq{"faq_topic": "livraison"}' },
  { title: "Commande", payload: "/ask_order_status" },
]

function message(id: number, sender: Message["sender"], content: string, extra: Partial<Message> = {}): Message {
  return {
    id,
    conversation_id: 1,
    sender,
    content,
    intent: null,
    confidence: null,
    buttons: [],
    created_at: `2026-11-29T10:0${id}:00+03:00`,
    ...extra,
  }
}

function conversation(extra: Partial<ConversationDetail> = {}): ConversationDetail {
  return {
    id: 1,
    state: "EN_COURS_BOT",
    is_active: true,
    fallback_count: 0,
    satisfaction: null,
    client: { id: 7, name: "Rova Rakoto", role: "client" },
    agent: null,
    started_at: "2026-11-29T10:00:00+03:00",
    last_activity_at: "2026-11-29T10:05:00+03:00",
    ended_at: null,
    messages: [],
    ...extra,
  }
}

function envelope(type: string, data: Record<string, unknown>, conversationId = 1): WsEnvelope {
  return { type, conversation_id: conversationId, data, ts: "2026-11-29T10:06:00+03:00" }
}

describe("mergeMessages", () => {
  it("ne duplique pas un message reçu par REST puis par WebSocket, et trie par id", () => {
    const merged = mergeMessages([message(2, "bot", "b")], [message(1, "client", "a"), message(2, "bot", "b")])
    expect(merged.map((m) => m.id)).toEqual([1, 2])
  })
})

describe("applyRealtimeEvent", () => {
  it("ajoute le message d'un événement message.sent", () => {
    const updated = applyRealtimeEvent(
      conversation(),
      envelope("message.sent", { message: message(3, "agent", "Bonjour") }),
    )
    expect(updated?.messages.map((m) => m.content)).toEqual(["Bonjour"])
  })

  it("remplace l'état et l'agent sans perdre l'historique", () => {
    const current = conversation({ messages: [message(1, "client", "Un humain svp")] })
    const updated = applyRealtimeEvent(
      current,
      envelope("agent.assigned", {
        conversation: { ...current, state: "EN_COURS_AGENT", agent: { id: 2, name: "Fanja Rakotomalala", role: "agent" } },
      }),
    )
    expect(updated?.state).toBe("EN_COURS_AGENT")
    expect(updated?.agent?.name).toBe("Fanja Rakotomalala")
    expect(updated?.messages).toHaveLength(1)
  })

  it("ignore les événements d'une autre conversation", () => {
    const current = conversation()
    expect(applyRealtimeEvent(current, envelope("message.sent", { message: message(9, "bot", "x") }, 2))).toBe(current)
  })
})

describe("speakerFor", () => {
  it.each([
    ["EN_COURS_BOT", "bot", "Assistant Tsenako"],
    ["CLARIFICATION", "bot", "Assistant Tsenako"],
    ["EN_ATTENTE_AGENT", "waiting", "En attente d'un conseiller"],
    ["RESOLUE", "ended", "Conversation terminée"],
    ["ABANDONNEE", "ended", "Conversation fermée"],
  ] as const)("%s → %s", (state, kind, title) => {
    expect(speakerFor({ state, agent: null })).toMatchObject({ kind, title })
  })

  it("dit qui a clôturé quand un conseiller est intervenu", () => {
    const speaker = speakerFor({ state: "RESOLUE", agent: { id: 2, name: "Fanja Rakotomalala", role: "agent" } })
    expect(speaker).toMatchObject({ title: "Demande traitée", subtitle: "Clôturée par Fanja" })
  })

  it("nomme le conseiller qui répond", () => {
    const speaker = speakerFor({ state: "EN_COURS_AGENT", agent: { id: 2, name: "Fanja Rakotomalala", role: "agent" } })
    expect(speaker).toMatchObject({ kind: "agent", title: "Fanja Rakotomalala" })
  })
})

describe("buildTimeline", () => {
  it("affiche le titre du bouton plutôt que le payload Rasa", () => {
    const timeline = buildTimeline(
      conversation({
        messages: [
          message(1, "bot", "Bonjour", { buttons: GREETING_BUTTONS }),
          message(2, "client", "/ask_order_status"),
        ],
      }),
    )
    const client = timeline.find((item) => item.kind === "message" && item.message.id === 2)
    expect(client).toMatchObject({ text: "Commande" })
  })

  it("annonce l'arrivée du conseiller et étiquette ses messages", () => {
    const timeline = buildTimeline(
      conversation({
        state: "EN_COURS_AGENT",
        agent: { id: 2, name: "Fanja Rakotomalala", role: "agent" },
        messages: [
          message(1, "client", "Un conseiller"),
          message(2, "bot", "Je vous mets en relation."),
          message(3, "agent", "Bonjour, je suis Fanja."),
          message(4, "agent", "Que puis-je faire ?"),
        ],
      }),
    )
    const summary = timeline.map((item) => (item.kind === "event" ? `event:${item.text}` : `${item.message.id}:${item.label ?? ""}`))
    expect(summary).toEqual(["1:", "2:", "event:Fanja a rejoint la conversation", "3:Fanja", "4:"])
  })

  it("montre les messages système comme des lignes d'événement", () => {
    const timeline = buildTimeline(
      conversation({ messages: [message(1, "system", "Notre assistant est momentanément indisponible.")] }),
    )
    expect(timeline).toEqual([
      { kind: "event", id: "system-1", text: "Notre assistant est momentanément indisponible.", icon: "info" },
    ])
  })

  it("signale la transmission pendant l'attente d'un conseiller", () => {
    const timeline = buildTimeline(conversation({ state: "EN_ATTENTE_AGENT", messages: [message(1, "client", "Colis cassé")] }))
    expect(timeline.at(-1)).toMatchObject({ kind: "event", text: "Conversation transmise à un conseiller" })
  })

  it("n'affiche l'heure qu'à la fin d'une suite de messages du même auteur", () => {
    const timeline = buildTimeline(
      conversation({ messages: [message(1, "bot", "a"), message(2, "bot", "b"), message(3, "client", "c")] }),
    )
    expect(timeline.map((item) => item.kind === "message" && item.showTime)).toEqual([false, true, true])
  })
})

describe("currentQuickReplies", () => {
  it("propose les boutons du dernier message du bot", () => {
    const current = conversation({ messages: [message(1, "bot", "Bonjour", { buttons: GREETING_BUTTONS })] })
    expect(currentQuickReplies(current)).toEqual(GREETING_BUTTONS)
  })

  it("ne propose rien une fois que le client a répondu ou qu'un conseiller a repris", () => {
    const answered = conversation({
      messages: [message(1, "bot", "Bonjour", { buttons: GREETING_BUTTONS }), message(2, "client", "Bonjour")],
    })
    expect(currentQuickReplies(answered)).toEqual([])
    const handedOver = conversation({
      state: "EN_COURS_AGENT",
      messages: [message(1, "bot", "Bonjour", { buttons: GREETING_BUTTONS })],
    })
    expect(currentQuickReplies(handedOver)).toEqual([])
  })

  it("propose « Parler à un conseiller » après un message système ou une incompréhension", () => {
    const down = conversation({ messages: [message(1, "system", "Notre assistant est momentanément indisponible.")] })
    expect(currentQuickReplies(down)).toEqual([REQUEST_HUMAN])

    const clarification = conversation({
      state: "CLARIFICATION",
      messages: [message(1, "bot", "Pouvez-vous reformuler ?")],
    })
    expect(currentQuickReplies(clarification)).toEqual([REQUEST_HUMAN])
  })

  it("affiche le titre du bouton conseiller dans l'historique", () => {
    const timeline = buildTimeline(conversation({ messages: [message(1, "client", REQUEST_HUMAN.payload)] }))
    expect(timeline[0]).toMatchObject({ text: "Parler à un conseiller" })
  })
})

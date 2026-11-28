import { describe, expect, it } from "vitest"

import type { Conversation } from "@/types/conversation"

import { clientSpeaker, elapsed, isMineToAnswer, reasonLabel, splitConversations } from "./agent-model"

function conversation(extra: Partial<Conversation> = {}): Conversation {
  return {
    id: 1,
    state: "EN_COURS_AGENT",
    is_active: true,
    fallback_count: 0,
    satisfaction: null,
    client: { id: 7, name: "Lova Andriamanana", role: "client" },
    agent: { id: 2, name: "Fanja Rakotomalala", role: "agent" },
    started_at: "2026-11-29T10:00:00+03:00",
    last_activity_at: "2026-11-29T10:05:00+03:00",
    ended_at: null,
    ...extra,
  }
}

describe("elapsed", () => {
  const now = new Date("2026-11-29T12:00:00+03:00").getTime()
  it.each([
    ["2026-11-29T11:59:40+03:00", "à l'instant"],
    ["2026-11-29T11:56:00+03:00", "4 min"],
    ["2026-11-29T09:55:00+03:00", "2 h 05"],
  ])("%s → %s", (from, expected) => {
    expect(elapsed(from, now)).toBe(expected)
  })
})

describe("reasonLabel", () => {
  it("traduit les motifs de RM1 et garde un motif inconnu tel quel", () => {
    expect(reasonLabel("complain")).toBe("Réclamation")
    expect(reasonLabel("low_confidence")).toBe("Assistant sans réponse")
    expect(reasonLabel("autre")).toBe("autre")
  })
})

describe("splitConversations", () => {
  it("sépare les conversations en cours des terminées", () => {
    const { active, ended } = splitConversations([
      conversation({ id: 1 }),
      conversation({ id: 2, state: "RESOLUE" }),
      conversation({ id: 3, state: "FERMEE" }),
    ])
    expect(active.map((c) => c.id)).toEqual([1])
    expect(ended.map((c) => c.id)).toEqual([2, 3])
  })
})

describe("clientSpeaker et isMineToAnswer", () => {
  it("nomme le client et dit que le conseiller répond", () => {
    expect(clientSpeaker(conversation(), 2)).toEqual({
      kind: "agent",
      title: "Lova Andriamanana",
      subtitle: "Vous répondez",
    })
    expect(isMineToAnswer(conversation(), 2)).toBe(true)
  })

  it("indique quand un autre conseiller s'en occupe", () => {
    expect(clientSpeaker(conversation(), 9).subtitle).toBe("Prise en charge par Fanja Rakotomalala")
    expect(isMineToAnswer(conversation(), 9)).toBe(false)
  })

  it("ne permet pas de répondre à une conversation en attente ou clôturée", () => {
    expect(isMineToAnswer(conversation({ state: "EN_ATTENTE_AGENT", agent: null }), 2)).toBe(false)
    expect(isMineToAnswer(conversation({ state: "RESOLUE" }), 2)).toBe(false)
    expect(clientSpeaker(conversation({ state: "EN_ATTENTE_AGENT", agent: null }), 2).subtitle).toBe(
      "En attente d'un conseiller",
    )
  })
})

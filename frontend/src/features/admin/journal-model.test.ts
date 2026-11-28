import { describe, expect, it } from "vitest"

import type { ConversationEvent } from "@/types/admin"

import { actorLabel, canAdminClose, eventDetail, eventLabel } from "./journal-model"

function event(type: string, payload: Record<string, unknown> = {}, extra: Partial<ConversationEvent> = {}): ConversationEvent {
  return {
    id: 1,
    conversation_id: 1,
    type,
    actor_role: "system",
    actor: null,
    payload,
    created_at: "2026-12-01T10:00:00+03:00",
    ...extra,
  }
}

describe("eventDetail", () => {
  it.each([
    ["message.received", { content: "Bonjour" }, "Bonjour"],
    ["nlu.understood", { intent: "ask_faq", confidence: 0.934 }, "ask_faq · confiance 93 %"],
    ["conversation.state_changed", { from: "NOUVELLE", to: "EN_COURS_BOT" }, "Nouvelle → Avec l'assistant"],
    ["conversation.state_changed", { from: null, to: "NOUVELLE" }, "Nouvelle"],
    ["conversation.escalated", { reason: "complain" }, "Réclamation"],
    ["agent.assigned", { agent_id: 4, mode: "auto" }, "Conseiller n° 4 · affectation automatique"],
    ["feedback.submitted", { satisfaction: 4 }, "Note : 4 sur 5"],
    ["session.started", { client_id: 1 }, null],
  ])("%s", (type, payload, expected) => {
    expect(eventDetail(event(type, payload))).toBe(expected)
  })
})

describe("libellés", () => {
  it("garde le type brut d'un événement inconnu", () => {
    expect(eventLabel("order.created")).toBe("order.created")
  })

  it("nomme l'auteur, ou « Système »", () => {
    expect(actorLabel(event("message.sent"))).toBe("Système")
    const actor = { id: 2, name: "Fanja", role: "agent" as const }
    expect(actorLabel(event("message.sent", {}, { actor_role: "agent", actor }))).toBe("Fanja (agent)")
  })
})

describe("clôture par l'administrateur", () => {
  it("n'est proposée que là où la machine à états l'accepte", () => {
    expect(canAdminClose("EN_COURS_BOT")).toBe(true)
    expect(canAdminClose("CLARIFICATION")).toBe(true)
    expect(canAdminClose("EN_COURS_AGENT")).toBe(true)
    for (const state of ["NOUVELLE", "EN_ATTENTE_AGENT", "RESOLUE", "FERMEE", "ABANDONNEE"] as const) {
      expect(canAdminClose(state)).toBe(false)
    }
  })
})

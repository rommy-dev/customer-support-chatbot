import { describe, expect, it } from "vitest"

import type { Conversation } from "@/types/conversation"

import { historyPath, historySubtitle, historyTitle } from "./history-model"

function conversation(extra: Partial<Conversation> = {}): Conversation {
  return {
    id: 4,
    state: "FERMEE",
    is_active: false,
    fallback_count: 0,
    satisfaction: null,
    client: { id: 1, name: "Rova", role: "client" },
    agent: null,
    started_at: "2026-11-25T09:05:00+03:00",
    last_activity_at: "2026-11-25T09:10:00+03:00",
    ended_at: null,
    preview: "Comment retourner un article ?",
    ...extra,
  }
}

describe("historique", () => {
  it("titre avec la première question", () => {
    expect(historyTitle(conversation())).toBe("Comment retourner un article ?")
    expect(historyTitle(conversation({ preview: null }))).toBe("Conversation sans question écrite")
  })

  it("dit où en est la conversation", () => {
    expect(historySubtitle(conversation())).toMatch(/^Terminée · 25 nov\./)
  })

  it("ouvre une ancienne conversation en lecture seule", () => {
    expect(historyPath(conversation(), 9)).toBe("/client/conversations/4")
  })

  it("renvoie la conversation en cours vers l'écran principal", () => {
    expect(historyPath(conversation({ is_active: true, state: "EN_COURS_BOT" }), undefined)).toBe("/client")
    expect(historyPath(conversation(), 4)).toBe("/client")
  })
})

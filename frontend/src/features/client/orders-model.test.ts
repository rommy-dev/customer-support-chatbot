import { describe, expect, it } from "vitest"

import { orderSummary, trackMessage } from "./orders-model"

describe("commandes du client", () => {
  it("demande le suivi d'une commande en une phrase", () => {
    expect(trackMessage("CMD-10007")).toBe("Où en est ma commande CMD-10007 ?")
  })

  it("résume la date et le montant", () => {
    const summary = orderSummary({
      id: "CMD-10007",
      client_id: 1,
      status: "expediee",
      amount: "152000.00",
      ordered_at: "2026-11-25T12:00:00+03:00",
      delivered_at: null,
    }).replace(/\s/g, " ")
    expect(summary).toBe("25 nov. · 152 000 Ar")
  })
})

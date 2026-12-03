import { describe, expect, it } from "vitest"

import { formatPercent, formatScore, formatWait, intentLabel, plural, ratio } from "./stats-model"

describe("statistiques", () => {
  it("traduit les intentions et garde le nom des inconnues", () => {
    expect(intentLabel("nlu_fallback")).toBe("Message non compris")
    expect(intentLabel("ask_price")).toBe("ask_price")
  })

  it("met en forme à la française", () => {
    expect(formatPercent(0.25).replace(/\s/g, " ")).toBe("25 %")
    expect(formatScore(4.25)).toBe("4,3 / 5")
    expect(formatScore(null)).toBe("—")
  })

  it("écrit une durée d'attente", () => {
    expect(formatWait(null)).toBe("—")
    expect(formatWait(0.75)).toBe("45 s")
    expect(formatWait(4.2)).toBe("4 min")
    expect(formatWait(125)).toBe("2 h 05")
  })

  it("ne divise pas par zéro", () => {
    expect(ratio(1, 4)).toBe(0.25)
    expect(ratio(0, 0)).toBe(0)
  })

  it("accorde au pluriel", () => {
    expect(plural(2, "avis")).toBe("2 avis")
    expect(plural(1, "conversation")).toBe("1 conversation")
    expect(plural(3, "conversation")).toBe("3 conversations")
  })
})

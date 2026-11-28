import { fireEvent, render, screen } from "@testing-library/react"
import { describe, expect, it } from "vitest"

import { FormField } from "./form-field"

describe("FormField", () => {
  it("affiche puis masque le mot de passe", () => {
    render(<FormField id="password" label="Mot de passe" type="password" />)
    const input = screen.getByLabelText("Mot de passe")
    expect(input).toHaveAttribute("type", "password")

    fireEvent.click(screen.getByRole("button", { name: "Afficher le mot de passe" }))
    expect(input).toHaveAttribute("type", "text")

    fireEvent.click(screen.getByRole("button", { name: "Masquer le mot de passe" }))
    expect(input).toHaveAttribute("type", "password")
  })

  it("n'ajoute pas de bouton aux autres champs", () => {
    render(<FormField id="email" label="Email" type="email" />)
    expect(screen.queryByRole("button")).not.toBeInTheDocument()
  })
})

import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import { render, screen } from "@testing-library/react"
import { MemoryRouter } from "react-router"
import { describe, expect, it } from "vitest"

import type { ConversationDetail, ConversationState } from "@/types/conversation"
import type { Order } from "@/types/order"

import { OrderList } from "./OrderList"
import { CLIENT_CONVERSATION_KEY } from "./use-client-conversation"

const order: Order = {
  id: "CMD-10007",
  client_id: 7,
  status: "expediee",
  amount: "152000.00",
  ordered_at: "2026-11-25T12:00:00+03:00",
  delivered_at: null,
}

function renderWith(state: ConversationState) {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false, staleTime: Infinity } } })
  queryClient.setQueryData(["client-orders"], [order])
  queryClient.setQueryData<Partial<ConversationDetail>>(CLIENT_CONVERSATION_KEY, {
    id: 1,
    state,
    is_active: true,
    messages: [],
  })
  render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter>
        <OrderList />
      </MemoryRouter>
    </QueryClientProvider>,
  )
  return screen.getByRole("button", { name: "Suivre la commande CMD-10007" })
}

describe("OrderList", () => {
  it("laisse suivre une commande tant que l'assistant répond", () => {
    expect(renderWith("EN_COURS_BOT")).toBeEnabled()
  })

  it.each(["EN_ATTENTE_AGENT", "EN_COURS_AGENT"] as const)(
    "désactive « Suivre » et explique pourquoi en %s",
    (state) => {
      const button = renderWith(state)
      expect(button).toBeDisabled()
      expect(button).toHaveAccessibleDescription(/conseiller s'occupe de vous/)
    },
  )
})

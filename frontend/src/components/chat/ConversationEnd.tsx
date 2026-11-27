import { MessagesSquareIcon } from "lucide-react"
import { useState } from "react"
import { cn } from "cn"

import { Button } from "@/components/ui/button"
import type { ConversationState } from "@/types/conversation"

const SCORES = [1, 2, 3, 4, 5] as const

interface ConversationEndProps {
  state: ConversationState
  satisfaction: number | null
  onRate: (score: number) => void
  rating: boolean
  onNew: () => void
  starting: boolean
}

/**
 * Remplace le compositeur quand le client ne peut plus écrire :
 * évaluation d'une demande traitée, puis ouverture d'une nouvelle conversation.
 */
export function ConversationEnd({ state, satisfaction, onRate, rating, onNew, starting }: ConversationEndProps) {
  const [score, setScore] = useState<number | null>(null)
  const [missing, setMissing] = useState(false)

  return (
    <div className="border-t border-ink-border">
      <div className="mx-auto flex max-w-[44rem] flex-col gap-4 px-4 py-5 sm:px-6">
        {state === "RESOLUE" ? (
          <form
            onSubmit={(event) => {
              event.preventDefault()
              if (score) onRate(score)
              else setMissing(true)
            }}
            className="flex flex-col gap-4"
          >
            <fieldset className="flex flex-col gap-3">
              <legend className="text-sm font-medium">
                Votre demande est traitée. Comment s'est passé cet échange&nbsp;?
              </legend>
              <div className="flex flex-col gap-1.5">
                <div className="grid grid-cols-5 gap-2 sm:w-fit sm:grid-cols-[repeat(5,3rem)]">
                  {SCORES.map((value) => (
                    <label key={value} className="relative">
                      <input
                        type="radio"
                        name="satisfaction"
                        value={value}
                        checked={score === value}
                        onChange={() => {
                          setScore(value)
                          setMissing(false)
                        }}
                        className="peer sr-only"
                      />
                      <span
                        className={cn(
                          "flex h-11 cursor-pointer items-center justify-center rounded-lg border text-base font-semibold tabular-nums transition-colors duration-200 peer-focus-visible:outline-2 peer-focus-visible:outline-offset-3 peer-focus-visible:outline-ink-foreground",
                          score === value
                            ? "border-ink-foreground bg-ink-foreground text-ink"
                            : "border-ink-border text-ink-foreground hover:bg-ink-foreground/8",
                        )}
                      >
                        {value}
                        <span className="sr-only"> sur 5</span>
                      </span>
                    </label>
                  ))}
                </div>
                <div className="flex justify-between text-xs text-ink-muted sm:w-[16.5rem]">
                  <span>Pas satisfait</span>
                  <span>Très satisfait</span>
                </div>
              </div>
            </fieldset>
            <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:gap-4">
              <Button type="submit" variant="accent" size="xl" className="sm:w-fit" disabled={rating}>
                {rating ? "Envoi…" : "Envoyer mon avis"}
              </Button>
              {missing ? (
                <p role="alert" className="text-sm text-ink-foreground">
                  Choisissez d'abord une note de 1 à 5.
                </p>
              ) : (
                <button
                  type="button"
                  onClick={onNew}
                  disabled={starting}
                  className="self-start px-1 py-2 text-sm text-ink-muted underline-offset-4 hover:text-ink-foreground hover:underline disabled:opacity-50 sm:self-auto"
                >
                  Passer et poser une autre question
                </button>
              )}
            </div>
          </form>
        ) : (
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <p className="text-sm text-ink-muted">
              {satisfaction
                ? `Merci pour votre avis (${satisfaction}/5). Une autre question ?`
                : state === "ABANDONNEE"
                  ? "Cette conversation s'est fermée faute de message. Vous pouvez en ouvrir une nouvelle."
                  : "Cette conversation est terminée. Une autre question ?"}
            </p>
            <Button variant="accent" size="xl" onClick={onNew} disabled={starting} className="shrink-0">
              <MessagesSquareIcon aria-hidden />
              {starting ? "Ouverture…" : "Nouvelle conversation"}
            </Button>
          </div>
        )}
      </div>
    </div>
  )
}

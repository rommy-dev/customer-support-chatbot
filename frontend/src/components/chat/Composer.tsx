import { SendHorizontalIcon } from "lucide-react"
import { type FormEvent, type KeyboardEvent, useId, useRef, useState } from "react"

import { Button } from "@/components/ui/button"

const MAX_LENGTH = 2000

interface ComposerProps {
  placeholder: string
  disabled?: boolean
  /** Un message part : on peut écrire le suivant, mais pas encore l'envoyer. */
  sending?: boolean
  onSend: (text: string) => void
  onTyping?: (typing: boolean) => void
}

/** Zone de saisie : Entrée envoie, Maj + Entrée passe à la ligne. */
export function Composer({ placeholder, disabled, sending, onSend, onTyping }: ComposerProps) {
  const [text, setText] = useState("")
  const ref = useRef<HTMLTextAreaElement>(null)
  const hintId = useId()
  const trimmed = text.trim()

  const resize = () => {
    const el = ref.current
    if (!el) return
    el.style.height = "auto"
    el.style.height = `${Math.min(el.scrollHeight, 160)}px`
  }

  const submit = (event?: FormEvent) => {
    event?.preventDefault()
    if (!trimmed || disabled || sending) return
    onSend(trimmed)
    setText("")
    requestAnimationFrame(resize)
    ref.current?.focus()
  }

  const onKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault()
      submit()
    }
  }

  return (
    <form onSubmit={submit} className="border-t border-ink-border">
      <div className="mx-auto flex max-w-[44rem] items-end gap-2 px-4 pt-3 pb-[max(0.75rem,env(safe-area-inset-bottom))] sm:px-6 sm:pb-4">
        <label htmlFor={`${hintId}-input`} className="sr-only">
          Votre message
        </label>
        <textarea
          id={`${hintId}-input`}
          ref={ref}
          rows={1}
          value={text}
          maxLength={MAX_LENGTH}
          placeholder={placeholder}
          disabled={disabled}
          aria-describedby={hintId}
          onChange={(event) => {
            setText(event.target.value)
            resize()
            onTyping?.(event.target.value.trim().length > 0)
          }}
          onBlur={() => onTyping?.(false)}
          onKeyDown={onKeyDown}
          className="max-h-40 min-h-11 flex-1 resize-none rounded-xl border border-ink-border bg-ink-raised px-4 py-2.5 text-base leading-snug text-ink-foreground caret-ink-foreground transition-colors duration-200 outline-none placeholder:text-ink-muted focus-visible:border-ink-foreground/50 disabled:opacity-50 sm:text-[0.95rem]"
        />
        <Button
          type="submit"
          variant="inverse"
          className="h-11 gap-2 px-4 disabled:border-ink-border disabled:bg-transparent disabled:text-ink-muted disabled:opacity-100"
          disabled={disabled || sending || !trimmed}
          aria-label="Envoyer le message"
        >
          <SendHorizontalIcon aria-hidden />
          <span className="hidden sm:inline">Envoyer</span>
        </Button>
      </div>
      <p id={hintId} className="sr-only">
        Entrée pour envoyer, Maj + Entrée pour aller à la ligne.
      </p>
    </form>
  )
}

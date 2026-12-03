import { HeadsetIcon, MessagesSquareIcon, PackageSearchIcon } from "lucide-react"
import { useEffect, useRef, useState } from "react"
import { Link } from "react-router"
import { cn } from "cn"

import { Button } from "@/components/ui/button"
import { ASSISTANT_THEMES } from "@/data/assistant"
import { usePrefersReducedMotion, useInView } from "@/hooks/use-in-view"

type Line =
  | { kind: "bot"; text: string; chips?: string[] }
  | { kind: "user"; text: string }
  | { kind: "event"; text: string }

/**
 * Date de CMD-10234 dans les données de démo : passée il y a 2 jours et 3 heures
 * (backend/scripts/seed.py). La réponse affichée est donc celle que donne le bot sur une
 * base fraîchement remplie.
 */
const DEMO_ORDER_DATE = new Intl.DateTimeFormat("fr-FR").format(new Date(Date.now() - (2 * 24 + 3) * 3_600_000))

/**
 * Exemple de conversation fourni pour le projet, avec les réponses exactes du bot
 * (rasa/domain.yml, knowledge_base/faq.json, action_order_status).
 */
const SCRIPT: Line[] = [
  { kind: "user", text: "Bonjour" },
  { kind: "bot", text: "Bonjour, je suis l'assistant Tsenako. Sur quel sujet puis-je vous aider ?", chips: ASSISTANT_THEMES },
  { kind: "user", text: "vous prenez mvola ?" },
  {
    kind: "bot",
    text: "Nous acceptons MVola, Orange Money, Airtel Money, la carte bancaire (Visa et Mastercard) et le paiement à la livraison.",
  },
  { kind: "user", text: "où en est ma commande" },
  { kind: "bot", text: "Quel est votre numéro de commande (format CMD-12345) ?" },
  { kind: "user", text: "CMD-10234" },
  {
    kind: "bot",
    text: `Votre commande CMD-10234 a été expédiée, elle est en route. Passée le ${DEMO_ORDER_DATE}, montant : 95 000 Ar.`,
  },
  { kind: "user", text: "mon colis précédent est arrivé cassé !!" },
  { kind: "bot", text: "Je suis sincèrement désolé pour ce désagrément." },
  {
    kind: "bot",
    text: "Je vous mets en relation avec un conseiller. Il verra tout notre échange : vous n'aurez pas à vous répéter.",
  },
  { kind: "event", text: "Conversation transmise à un conseiller" },
]

const STEP_MS = { user: 900, bot: 1300, event: 900 } as const
/** Lignes visibles d'emblée : le panneau n'est jamais vide, la suite se rejoue à l'écran. */
const INITIAL_LINES = 4
const TYPING_MS = 750
/** Fin de conversation : pause de lecture, fondu, puis l'exemple reprend du début (boucle infinie). */
const LOOP_PAUSE_MS = 3500
const FADE_MS = 400

const CAPABILITIES = [
  {
    icon: MessagesSquareIcon,
    title: "Les réponses de notre FAQ",
    text: "Livraison, commandes, retours, paiement, compte et horaires. Il comprend « MVola » comme une question de paiement, « colis » comme une question de livraison.",
  },
  {
    icon: PackageSearchIcon,
    title: "Le suivi de vos commandes",
    text: "Donnez votre numéro CMD : il vérifie la commande et vous dit si elle est en préparation, expédiée, livrée ou annulée.",
  },
  {
    icon: HeadsetIcon,
    title: "Un conseiller quand il le faut",
    text: "Sur simple demande, en cas de réclamation, ou s'il ne vous comprend pas deux fois : un conseiller humain reprend la conversation.",
  },
]

function ChatReplay() {
  const reduced = usePrefersReducedMotion()
  const [ref, inView] = useInView<HTMLDivElement>(0.4)
  const [shown, setShown] = useState(reduced ? SCRIPT.length : INITIAL_LINES)
  const [typing, setTyping] = useState(false)
  const [run, setRun] = useState(0)
  const [fading, setFading] = useState(false)

  useEffect(() => {
    if (!inView || reduced) return
    if (shown >= SCRIPT.length) {
      const timers = [
        window.setTimeout(() => setFading(true), LOOP_PAUSE_MS),
        window.setTimeout(() => {
          setShown(0)
          setRun((n) => n + 1)
          setFading(false)
        }, LOOP_PAUSE_MS + FADE_MS),
      ]
      return () => timers.forEach((id) => window.clearTimeout(id))
    }
    const next = SCRIPT[shown]
    const delay = shown === 0 ? 400 : STEP_MS[SCRIPT[shown - 1].kind]
    const timers: number[] = []
    if (next.kind === "bot") {
      timers.push(window.setTimeout(() => setTyping(true), delay))
      timers.push(
        window.setTimeout(() => {
          setTyping(false)
          setShown((n) => n + 1)
        }, delay + TYPING_MS),
      )
    } else {
      timers.push(window.setTimeout(() => setShown((n) => n + 1), delay))
    }
    return () => timers.forEach((id) => window.clearTimeout(id))
  }, [inView, reduced, shown, run])

  // La conversation reste ancrée en bas ; on peut remonter jusqu'à l'accueil.
  const listRef = useRef<HTMLOListElement>(null)
  useEffect(() => {
    const list = listRef.current
    if (list) list.scrollTop = list.scrollHeight
  }, [shown, typing])

  return (
    <div ref={ref} className="relative">
      <div className="overflow-hidden rounded-2xl border border-ink-border bg-ink-raised shadow-[0_30px_80px_-30px_oklch(0_0_0/0.7)]">
        <div className="flex items-center justify-between gap-4 border-b border-ink-border px-5 py-4">
          <div className="flex items-center gap-3">
            <span className="flex size-9 items-center justify-center rounded-full bg-ink-foreground text-ink">
              <MessagesSquareIcon className="size-4" aria-hidden />
            </span>
            <div>
              <p className="text-sm font-semibold whitespace-nowrap">Assistant Tsenako</p>
              <p className="text-xs text-ink-muted">Réponses préparées, en français</p>
            </div>
          </div>
          <span className="shrink-0 rounded-full border border-ink-border px-2.5 py-1 text-xs whitespace-nowrap text-ink-muted">
            Exemple
          </span>
        </div>

        <ol
          ref={listRef}
          aria-label="Exemple de conversation avec l'assistant"
          style={{ transitionDuration: `${FADE_MS}ms` }}
          className={cn(
            "flex h-[28rem] flex-col gap-3 overflow-y-auto overscroll-contain px-4 py-5 transition-opacity ease-out [mask-image:linear-gradient(to_bottom,transparent,black_2.5rem)] [scrollbar-width:thin] sm:h-[32rem] sm:px-5",
            fading && "opacity-0",
          )}
        >
          {SCRIPT.slice(0, shown).map((line, index) => (
            <li
              key={`${run}-${index}`}
              className={cn(
                index === 0 && "mt-auto",
                (run > 0 || index >= INITIAL_LINES) &&
                  "animate-in duration-500 ease-out-expo fade-in slide-in-from-bottom-2",
              )}
            >
              {line.kind === "event" ? (
                <p className="flex items-center justify-center gap-2 py-1 text-xs font-medium text-ink-foreground">
                  <HeadsetIcon className="size-3.5" aria-hidden />
                  {line.text}
                </p>
              ) : (
                <div className={cn("flex flex-col gap-2", line.kind === "user" ? "items-end" : "items-start")}>
                  <p
                    className={cn(
                      "max-w-[85%] rounded-2xl px-4 py-2.5 text-[0.93rem] leading-snug",
                      line.kind === "user"
                        ? "rounded-br-md bg-ink-foreground text-ink"
                        : "rounded-bl-md bg-ink-foreground/9 text-ink-foreground",
                    )}
                  >
                    <span className="sr-only">{line.kind === "user" ? "Client : " : "Assistant : "}</span>
                    {line.text}
                  </p>
                  {line.kind === "bot" && line.chips && (
                    <ul className="flex max-w-[92%] flex-wrap gap-1.5" aria-label="Thèmes proposés">
                      {line.chips.map((chip) => (
                        <li key={chip} className="rounded-full border border-ink-border px-3 py-1 text-xs text-ink-muted">
                          {chip}
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              )}
            </li>
          ))}
          {typing && (
            <li aria-hidden className="flex">
              <span className="flex gap-1 rounded-2xl rounded-bl-md bg-ink-foreground/9 px-4 py-3.5">
                {[0, 1, 2].map((dot) => (
                  <span
                    key={dot}
                    className="size-1.5 animate-pulse rounded-full bg-ink-muted"
                    style={{ animationDelay: `${dot * 160}ms` }}
                  />
                ))}
              </span>
            </li>
          )}
        </ol>
      </div>
    </div>
  )
}

export function AssistantSection() {
  return (
    <section id="assistant" aria-labelledby="assistant-title" className="bg-ink text-ink-foreground">
      <div className="mx-auto grid max-w-7xl gap-14 px-4 py-24 sm:px-6 lg:grid-cols-12 lg:items-center lg:gap-10 lg:px-8 lg:py-32">
        <div className="lg:col-span-6 lg:pr-8">
          <h2
            id="assistant-title"
            className="text-[clamp(2.25rem,4.5vw,3.5rem)] leading-[1.02] font-semibold tracking-[-0.03em]"
          >
            Une question&nbsp;? L'assistant répond, un conseiller prend le relais.
          </h2>
          <p className="mt-6 max-w-xl text-lg leading-relaxed text-ink-muted">
            Les questions courantes ont leur réponse tout de suite. Et quand il faut un humain, la
            conversation lui est transmise telle quelle&nbsp;: vous n'avez rien à répéter.
          </p>

          <ul className="mt-12 grid gap-8">
            {CAPABILITIES.map(({ icon: Icon, title, text }) => (
              <li key={title} className="flex gap-4">
                <Icon className="mt-0.5 size-6 shrink-0 text-ink-foreground" aria-hidden />
                <div>
                  <h3 className="text-lg font-semibold">{title}</h3>
                  <p className="mt-1 max-w-[34rem] leading-relaxed text-ink-muted">{text}</p>
                </div>
              </li>
            ))}
          </ul>

          <div className="mt-12 flex flex-col gap-3 sm:flex-row sm:items-center">
            <Button variant="accent" size="xl" render={<Link to="/client" />} nativeButton={false}>
              <MessagesSquareIcon aria-hidden />
              Ouvrir l'assistant
            </Button>
            <Link to="/register" className="px-2 py-2 text-sm text-ink-muted underline-offset-4 hover:text-ink-foreground hover:underline">
              Pas encore de compte&nbsp;? Créez-le
            </Link>
          </div>

          <p className="mt-8 max-w-xl text-sm leading-relaxed text-ink-muted">
            L'assistant répond en français, à partir de réponses préparées par notre équipe. Il ne passe, ne
            modifie ni n'annule de commande&nbsp;: pour cela, il vous oriente vers un conseiller.
          </p>
        </div>

        <div className="lg:col-span-6">
          <ChatReplay />
        </div>
      </div>
    </section>
  )
}

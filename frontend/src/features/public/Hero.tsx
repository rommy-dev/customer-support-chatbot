import { MessagesSquareIcon } from "lucide-react"
import { Link } from "react-router"

import { Button } from "@/components/ui/button"
import { ASSISTANT_THEMES } from "@/data/assistant"
import { findProduct } from "@/data/catalog"

const headphones = findProduct("TSE-006")
const kettle = findProduct("TSE-002")
const lamp = findProduct("TSE-009")

export function Hero() {
  return (
    <section
      id="accueil"
      aria-labelledby="hero-title"
      className="hero-stage relative isolate overflow-hidden text-ink-foreground"
    >
      <div aria-hidden className="hero-grain pointer-events-none absolute inset-0" />

      <div className="relative mx-auto grid min-h-[min(100svh,58rem)] max-w-7xl grid-rows-[auto_1fr] gap-6 px-4 pt-28 pb-10 sm:px-6 lg:grid-cols-12 lg:grid-rows-1 lg:items-center lg:gap-8 lg:px-8 lg:pt-24 lg:pb-16">
        {/* Texte */}
        <div className="max-w-xl lg:col-span-6 lg:max-w-none">
          <h1
            id="hero-title"
            className="text-[clamp(2.75rem,6.2vw,5.25rem)] leading-[0.98] font-semibold tracking-[-0.035em]"
          >
            Votre marché, à&nbsp;portée de&nbsp;main.
          </h1>
          <p className="mt-6 max-w-[34rem] text-lg leading-relaxed text-ink-muted">
            High-tech, électroménager et déco, en Ariary. Une question sur la livraison ou le paiement&nbsp;?
            L'assistant Tsenako répond tout de suite, et un conseiller prend le relais si besoin.
          </p>

          <div className="mt-9 flex flex-col gap-3 sm:flex-row">
            <Button variant="inverse" size="xl" render={<a href="#catalogue" />} nativeButton={false}>
              Voir le catalogue
            </Button>
            <Button variant="accent" size="xl" render={<Link to="/client" />} nativeButton={false}>
              Demander à l'assistant
              <MessagesSquareIcon aria-hidden />
            </Button>
          </div>

          <div className="mt-10">
            <p id="themes-assistant" className="text-sm text-ink-muted">
              L'assistant vous répond sur&nbsp;:
            </p>
            <ul aria-labelledby="themes-assistant" className="mt-3 flex flex-wrap gap-2">
              {ASSISTANT_THEMES.map((theme) => (
                <li key={theme}>
                  <Link
                    to="/client"
                    className="inline-flex h-9 items-center rounded-full border border-ink-border px-4 text-sm font-medium text-ink-foreground transition-colors hover:border-ink-foreground/40 hover:bg-ink-foreground/8"
                  >
                    {theme}
                  </Link>
                </li>
              ))}
            </ul>
          </div>
        </div>

        {/* Composition produit dans le faisceau de lumière */}
        <div className="relative lg:col-span-6 lg:h-full">
          <div
            className="hero-spot relative mx-auto aspect-square w-full max-w-[24rem] sm:max-w-[30rem] lg:absolute lg:inset-y-0 lg:right-0 lg:my-auto lg:w-full lg:max-w-[42rem]"
          >
            <img
              src="/images/hero/lampe-led.jpg"
              alt={lamp.name}
              width={900}
              height={900}
              className="absolute top-[9%] left-[7%] w-[44%] mix-blend-multiply"
            />
            <img
              src="/images/hero/casque.jpg"
              alt={headphones.name}
              width={900}
              height={900}
              className="absolute top-[27%] left-[34%] w-[42%] mix-blend-multiply"
            />
            <img
              src="/images/hero/bouilloire.jpg"
              alt={kettle.name}
              width={900}
              height={900}
              className="absolute right-[7%] bottom-[16%] w-[27%] mix-blend-multiply"
            />
          </div>
        </div>
      </div>
    </section>
  )
}

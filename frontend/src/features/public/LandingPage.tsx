import { useEffect } from "react"

import { PublicFooter } from "@/components/layout/PublicFooter"
import { PublicNavbar } from "@/components/layout/PublicNavbar"

import { AssistantSection } from "./AssistantSection"
import { CatalogSection } from "./CatalogSection"
import { ClosingSection } from "./ClosingSection"
import { Hero } from "./Hero"

/** Page publique « / » : hero, catalogue par rayon, assistant, paiement, compte. */
export default function LandingPage() {
  useEffect(() => {
    document.title = "Tsenako · Votre marché, à portée de main"
  }, [])

  return (
    <>
      <a
        href="#catalogue"
        className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-[60] focus:rounded-md focus:bg-accent focus:px-4 focus:py-2 focus:text-accent-foreground"
      >
        Aller au catalogue
      </a>
      <PublicNavbar />
      <main>
        <Hero />
        <CatalogSection />
        <AssistantSection />
        <ClosingSection />
      </main>
      <PublicFooter />
    </>
  )
}

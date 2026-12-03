import { Link } from "react-router"

import { Button } from "@/components/ui/button"
import { useAuthStore } from "@/stores/auth-store"
import { ROLE_HOME } from "@/lib/roles"

/** Moyens de paiement listés dans la FAQ de l'assistant. */
const PAYMENTS = ["MVola", "Orange Money", "Airtel Money", "Carte bancaire", "Paiement à la livraison"]

export function ClosingSection() {
  const user = useAuthStore((state) => state.user)

  return (
    <section aria-labelledby="paiement-title" className="bg-background">
      <div className="mx-auto max-w-7xl px-4 py-24 sm:px-6 lg:px-8 lg:py-28">
        <div className="grid gap-10 lg:grid-cols-12 lg:items-baseline">
          <h2 id="paiement-title" className="text-3xl font-semibold tracking-[-0.025em] sm:text-4xl lg:col-span-4">
            Payez comme vous voulez.
          </h2>
          <ul className="flex flex-wrap gap-x-8 gap-y-4 text-xl font-medium sm:text-2xl lg:col-span-8">
            {PAYMENTS.map((method) => (
              <li key={method} className="flex items-center gap-3">
                <span aria-hidden className="size-2 rounded-[3px] bg-foreground" />
                {method}
              </li>
            ))}
          </ul>
        </div>

        <div className="mt-24 flex flex-col gap-8 border-t pt-16 lg:flex-row lg:items-end lg:justify-between">
          <div className="max-w-2xl">
            <h2 className="text-[clamp(2rem,4vw,3rem)] leading-[1.05] font-semibold tracking-[-0.03em]">
              {user ? "Votre espace vous attend." : "Un compte, et l'assistant garde le fil."}
            </h2>
            <p className="mt-4 text-lg leading-relaxed text-muted-foreground">
              Avec votre compte client, vous discutez avec l'assistant et les conseillers, suivez vos commandes
              et retrouvez l'historique de vos conversations.
            </p>
          </div>
          <div className="flex flex-col gap-3 sm:flex-row">
            {user ? (
              <Button size="xl" render={<Link to={ROLE_HOME[user.role]} />} nativeButton={false}>
                Aller à mon espace
              </Button>
            ) : (
              <>
                <Button variant="accent" size="xl" render={<Link to="/register" />} nativeButton={false}>
                  Créer un compte
                </Button>
                <Button variant="outline" size="xl" render={<Link to="/login" />} nativeButton={false}>
                  Se connecter
                </Button>
              </>
            )}
          </div>
        </div>
      </div>
    </section>
  )
}

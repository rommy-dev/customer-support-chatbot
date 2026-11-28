// Mise en forme des statistiques, sans React : facile à tester.

/** Intentions de rasa/domain.yml (docs/conception/intentions.md). */
const INTENT_LABEL: Record<string, string> = {
  greet: "Salutation",
  goodbye: "Au revoir",
  thank: "Remerciement",
  affirm: "Confirmation",
  deny: "Refus",
  ask_faq: "Question fréquente",
  ask_order_status: "Suivi de commande",
  inform: "Information donnée",
  request_human: "Demande un conseiller",
  complain: "Réclamation",
  out_of_scope: "Hors sujet",
  nlu_fallback: "Message non compris",
}

export function intentLabel(intent: string): string {
  return INTENT_LABEL[intent] ?? intent
}

const percentFormat = new Intl.NumberFormat("fr-FR", { style: "percent", maximumFractionDigits: 0 })
const scoreFormat = new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 1 })

export const formatPercent = (ratio: number) => percentFormat.format(ratio)

export const formatScore = (score: number | null) => (score === null ? "—" : `${scoreFormat.format(score)} / 5`)

/** « 3 conversations » ; les mots en « s » (avis) sont invariables. */
export const plural = (count: number, word: string) => `${count} ${word}${count > 1 && !word.endsWith("s") ? "s" : ""}`

const ORDER_LABEL: Record<string, string> = {
  en_preparation: "En préparation",
  expediee: "Expédiées",
  livree: "Livrées",
  annulee: "Annulées",
}

export const orderLabel = (status: string) => ORDER_LABEL[status] ?? status

/** « 45 s », « 4 min », « 2 h 05 ». */
export function formatWait(minutes: number | null): string {
  if (minutes === null) return "—"
  if (minutes < 1) return `${Math.round(minutes * 60)} s`
  const rounded = Math.round(minutes)
  if (rounded < 60) return `${rounded} min`
  return `${Math.floor(rounded / 60)} h ${String(rounded % 60).padStart(2, "0")}`
}

export const ratio = (part: number, total: number) => (total ? part / total : 0)

const shortDay = new Intl.DateTimeFormat("fr-FR", { day: "numeric", month: "short" })

/** « 2026-11-28 » → « 28 nov. » (midi : aucun fuseau ne change le jour). */
export const formatShortDay = (date: string) => shortDay.format(new Date(`${date}T12:00:00`))

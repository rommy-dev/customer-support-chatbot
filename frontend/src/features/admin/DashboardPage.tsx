import { BotIcon, ChevronDownIcon, HeadsetIcon, PackageIcon, ShieldIcon, UsersIcon } from "lucide-react"
import { cn } from "cn"
import { type ReactNode, useState } from "react"
import { Link } from "react-router"

import { Button } from "@/components/ui/button"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { reasonLabel } from "@/features/agent/agent-model"
import { getApiErrorMessage } from "@/lib/api"
import type { CountItem, Stats } from "@/types/admin"
import type { ConversationState } from "@/types/conversation"

import { Gauge, HorizontalBars, PieWithLegend, RatingBars, Sparkline } from "./charts"
import { STATE_LABEL } from "./journal-model"
import { formatPercent, formatScore, formatWait, intentLabel, orderLabel, plural, ratio } from "./stats-model"
import { useStats } from "./use-journal"

const PERIODS = [
  { days: 7, label: "7 derniers jours" },
  { days: 30, label: "30 derniers jours" },
]

function Panel({
  title,
  action,
  className,
  children,
}: {
  title: string
  action?: ReactNode
  className?: string
  children: ReactNode
}) {
  return (
    <section className={cn("flex min-w-0 flex-col gap-4 rounded-2xl border border-ink-border bg-ink-raised p-4 sm:p-5", className)}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-lg font-semibold">{title}</h2>
        {action}
      </div>
      {children}
    </section>
  )
}

function Empty({ children }: { children: string }) {
  return <p className="rounded-xl border border-dashed border-ink-border px-4 py-8 text-center text-sm text-ink-muted">{children}</p>
}

/** Ligne « libellé … valeur » des cartes. */
function Line({ label, value }: { label: string; value: string }) {
  return (
    <p className="flex items-baseline gap-2 text-xs">
      <span className="text-ink-muted">{label}</span>
      <span className="flex-1 border-b border-dotted border-ink-border" aria-hidden />
      <span className="font-medium tabular-nums">{value}</span>
    </p>
  )
}

/** Ce qui se passe maintenant : clients en attente d'un humain et conversations actives. */
function LivePanel({ data, className }: { data: Stats; className?: string }) {
  const { live, accounts } = data
  return (
    <section
      className={cn(
        "flex flex-col justify-between gap-6 rounded-2xl border border-ink-border bg-ink-raised bg-linear-to-b from-transparent to-chart-line/25 p-5",
        className,
      )}
    >
      <div className="flex flex-col gap-1">
        <h2 className="text-lg font-semibold">En ce moment</h2>
        <p className="mt-4 text-[3.5rem] leading-none font-semibold tracking-[-0.03em]">{live.waiting}</p>
        <p className="text-ink-muted">{live.waiting > 1 ? "clients attendent" : "client attend"} un conseiller</p>
      </div>
      <div className="flex flex-col gap-2">
        <Line label="En file, sans conseiller" value={String(live.waiting)} />
        <Line label="Affectés, sans réponse" value={String(live.unanswered)} />
        <Line label="En échange avec un conseiller" value={String(live.with_agent)} />
        <Line label="Avec l'assistant" value={String(live.with_bot)} />
        <Line label="Conseillers disponibles" value={`${accounts.available_agents} sur ${accounts.agents}`} />
        <Line label="Attente moyenne" value={formatWait(data.average_wait_minutes)} />
      </div>
      <Button variant="inverse" size="xl" render={<Link to="/admin/journal" />} nativeButton={false}>
        Ouvrir le journal
      </Button>
    </section>
  )
}

function PeriodFilter({ days, onChange }: { days: number; onChange: (days: number) => void }) {
  const current = PERIODS.find((period) => period.days === days)?.label
  return (
    <DropdownMenu>
      <DropdownMenuTrigger aria-label={`Période : ${current}`} render={<Button variant="ink-outline" />}>
        {current}
        <ChevronDownIcon aria-hidden />
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="dark w-44">
        <DropdownMenuRadioGroup value={days} onValueChange={(value) => onChange(Number(value))}>
          {PERIODS.map((period) => (
            <DropdownMenuRadioItem key={period.days} value={period.days} closeOnClick>
              {period.label}
            </DropdownMenuRadioItem>
          ))}
        </DropdownMenuRadioGroup>
      </DropdownMenuContent>
    </DropdownMenu>
  )
}

const METRICS = [
  { key: "conversations", title: "Conversations" },
  { key: "messages", title: "Messages" },
  { key: "escalations", title: "Escalades" },
] as const

function ActivityPanel({ data, action, className }: { data: Stats; action: ReactNode; className?: string }) {
  const { series, previous, days } = data.activity
  return (
    <Panel title="Activité" action={action} className={className}>
      <div className="grid flex-1 gap-3 md:grid-cols-3">
        {METRICS.map(({ key, title }) => {
          const total = series.reduce((sum, day) => sum + day[key], 0)
          return (
            <div key={key} className="flex min-w-0 flex-col justify-between gap-3 rounded-xl bg-ink-foreground/6 p-4">
              <h3 className="font-medium">{title}</h3>
              <Sparkline data={series} metric={key} label={title} />
              <p className="text-[1.875rem] leading-tight font-semibold tracking-[-0.02em]">{total}</p>
              <div className="flex flex-col gap-1.5">
                <Line label="Période précédente" value={String(previous[key])} />
                <Line label="Moyenne par jour" value={(total / days).toLocaleString("fr-FR", { maximumFractionDigits: 1 })} />
              </div>
            </div>
          )
        })}
      </div>
    </Panel>
  )
}

function Account({
  icon,
  label,
  value,
  share,
}: {
  icon: ReactNode
  label: string
  value: string
  share: number
}) {
  return (
    <div className="flex items-center gap-3 rounded-2xl border border-ink-border bg-ink-raised p-4">
      <span className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-ink-foreground/8 [&>svg]:size-4.5" aria-hidden>
        {icon}
      </span>
      <div className="flex min-w-0 flex-1 flex-col gap-1.5">
        <p className="text-xs text-ink-muted">{label}</p>
        <p className="truncate font-medium">{value}</p>
        <span className="block h-1.5 overflow-hidden rounded-full bg-ink-border" aria-hidden>
          <span className="block h-full rounded-full bg-chart-line" style={{ width: `${share * 100}%` }} />
        </span>
      </div>
    </div>
  )
}

function Accounts({ data }: { data: Stats }) {
  const { accounts, orders } = data
  const totalOrders = orders.reduce((sum, item) => sum + item.count, 0)
  const delivered = orders.find((item) => item.key === "livree")?.count ?? 0
  return (
    <div className="grid gap-3 sm:grid-cols-2 xl:col-span-12 xl:grid-cols-4">
      <Account
        icon={<UsersIcon />}
        label={`Actifs : ${accounts.active_clients}`}
        value={plural(accounts.clients, "client")}
        share={ratio(accounts.active_clients, accounts.clients)}
      />
      <Account
        icon={<HeadsetIcon />}
        label={`Disponibles : ${accounts.available_agents}`}
        value={plural(accounts.agents, "agent")}
        share={ratio(accounts.available_agents, accounts.agents)}
      />
      <Account
        icon={<ShieldIcon />}
        label="Supervision"
        value={plural(accounts.admins, "administrateur")}
        share={ratio(accounts.admins, accounts.admins + accounts.agents)}
      />
      <Account
        icon={<PackageIcon />}
        label={`${orderLabel("livree")} : ${delivered}`}
        value={plural(totalOrders, "commande")}
        share={ratio(delivered, totalOrders)}
      />
    </div>
  )
}

function TeamPanel({ data, className }: { data: Stats; className?: string }) {
  return (
    <Panel title="Équipe du service client" className={className}>
      {data.agents.length === 0 ? (
        <Empty>Aucun conseiller pour l'instant.</Empty>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full min-w-[36rem] text-sm">
            <thead>
              <tr className="bg-ink-foreground/8 text-xs text-ink-muted [&>th]:px-3 [&>th]:py-2 [&>th]:text-right [&>th]:font-medium [&>th:first-child]:rounded-l-lg [&>th:first-child]:text-left [&>th:last-child]:rounded-r-lg">
                <th scope="col">Conseiller</th>
                <th scope="col">En cours</th>
                <th scope="col">Prises en charge</th>
                <th scope="col">Résolues</th>
                <th scope="col">Satisfaction</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-ink-border">
              {data.agents.map((agent) => (
                <tr key={agent.id} className="hover:bg-ink-foreground/6 [&>td]:px-3 [&>td]:py-3 [&>td]:text-right [&>td]:tabular-nums">
                  <th scope="row" className="px-3 py-3 text-left font-normal">
                    <span className="flex items-center gap-2">
                      <span
                        className={cn("size-2 shrink-0 rounded-full", agent.is_available ? "bg-success" : "border border-ink-muted")}
                        aria-hidden
                      />
                      <span className="flex flex-col">
                        <span className="font-medium">{agent.name}</span>
                        <span className="text-xs text-ink-muted">{agent.is_available ? "Disponible" : "Indisponible"}</span>
                      </span>
                    </span>
                  </th>
                  <td>{agent.active}</td>
                  <td>{agent.handled}</td>
                  <td>{agent.resolved}</td>
                  <td>{formatScore(agent.average_satisfaction)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Panel>
  )
}

function BarsPanel({
  title,
  items,
  label,
  series,
  empty,
  className,
}: {
  title: string
  items: CountItem[]
  label: (key: string) => string
  series: string
  empty: string
  className?: string
}) {
  return (
    <Panel title={title} className={className}>
      {items.length === 0 ? (
        <Empty>{empty}</Empty>
      ) : (
        <HorizontalBars label={series} data={items.map((item) => ({ name: label(item.key), count: item.count }))} />
      )}
    </Panel>
  )
}

/** Une couleur par motif (RM1), quel que soit son classement. */
const REASON_COLOR: Record<string, string> = {
  request_human: "var(--chart-cat-1)",
  complain: "var(--chart-cat-2)",
  low_confidence: "var(--chart-cat-3)",
}

/** Accueil de l'admin : activité, situation en direct, équipe, qualité et compréhension. */
export default function DashboardPage() {
  const [days, setDays] = useState(PERIODS[0].days)
  const stats = useStats(days)
  const data = stats.data

  if (!data) {
    return stats.isError ? (
      <div className="flex flex-col items-start gap-3">
        <p role="alert">{getApiErrorMessage(stats.error)}</p>
        <Button variant="ink-outline" onClick={() => void stats.refetch()}>
          Réessayer
        </Button>
      </div>
    ) : (
      <p className="text-ink-muted" aria-busy>
        Chargement des statistiques…
      </p>
    )
  }

  return (
    <div className="grid gap-3 sm:gap-4 xl:grid-cols-12">
      <h1 className="sr-only">Tableau de bord</h1>
      <LivePanel data={data} className="xl:col-span-3" />
      <ActivityPanel data={data} action={<PeriodFilter days={days} onChange={setDays} />} className="xl:col-span-9" />
      <Accounts data={data} />

      <TeamPanel data={data} className="xl:col-span-8" />
      <div className="flex min-w-0 flex-col gap-3 sm:gap-4 xl:col-span-4">
        <Panel title="Résolu par l'assistant" action={<BotIcon className="size-5 text-ink-muted" aria-hidden />}>
          <div className="flex items-center justify-between gap-4">
            <p className="text-sm text-ink-muted">
              Réglées sans conseiller : {data.bot_resolved_conversations} sur {data.resolved_conversations}.
              <span className="mt-3 block">
                Taux d'escalade : <strong className="text-ink-foreground">{formatPercent(data.escalation_rate)}</strong>
              </span>
            </p>
            <Gauge
              value={ratio(data.bot_resolved_conversations, data.resolved_conversations)}
              text={data.resolved_conversations ? formatPercent(ratio(data.bot_resolved_conversations, data.resolved_conversations)) : "—"}
            />
          </div>
        </Panel>
        <Panel title="Satisfaction" action={<p className="font-semibold">{formatScore(data.average_satisfaction)}</p>}>
          {data.ratings === 0 ? (
            <Empty>Aucun avis pour l'instant.</Empty>
          ) : (
            <RatingBars data={data.satisfaction_distribution.map((item) => ({ name: `${item.key} / 5`, count: item.count }))} />
          )}
        </Panel>
      </div>

      <BarsPanel
        title="Intentions fréquentes"
        items={data.top_intents}
        label={intentLabel}
        series="Messages"
        empty="Aucun message analysé pour l'instant."
        className="xl:col-span-4"
      />
      <Panel title="Motifs d'escalade" className="xl:col-span-4">
        {data.escalation_reasons.length === 0 ? (
          <Empty>Aucune escalade pour l'instant.</Empty>
        ) : (
          <PieWithLegend
            label="Motifs d'escalade"
            data={data.escalation_reasons.map((item) => ({
              name: reasonLabel(item.key),
              count: item.count,
              fill: REASON_COLOR[item.key] ?? "var(--ink-muted)",
            }))}
          />
        )}
      </Panel>
      <BarsPanel
        title="États des conversations"
        items={data.states}
        label={(state) => STATE_LABEL[state as ConversationState] ?? state}
        series="Conversations"
        empty="Aucune conversation pour l'instant."
        className="xl:col-span-4"
      />
    </div>
  )
}

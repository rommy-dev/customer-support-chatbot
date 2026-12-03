// Graphiques du tableau de bord (Recharts). Les graphiques à une série ont une seule
// teinte (--chart-line) ; le camembert a une couleur par part et une légende écrite.

import { useId } from "react"
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  LabelList,
  Pie,
  PieChart,
  PolarAngleAxis,
  RadialBar,
  RadialBarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts"

import type { DailyActivity, PeriodTotals } from "@/types/admin"

import { formatPercent, formatShortDay, ratio } from "./stats-model"

const LINE = "var(--chart-line)"
const TICK = { fill: "var(--ink-muted)", fontSize: 12 }

const TOOLTIP_PROPS = {
  contentStyle: {
    background: "var(--popover)",
    border: "1px solid var(--ink-border)",
    borderRadius: 8,
    color: "var(--ink-foreground)",
    fontSize: 12,
  },
  itemStyle: { color: "var(--ink-foreground)" },
  labelStyle: { color: "var(--ink-muted)" },
}

/** Courbe d'une mesure jour par jour, sans axes (les totaux sont écrits à côté). */
export function Sparkline({ data, metric, label }: { data: DailyActivity[]; metric: keyof PeriodTotals; label: string }) {
  const gradient = useId()
  return (
    <ResponsiveContainer width="100%" height={96}>
      <AreaChart data={data} margin={{ top: 6, right: 4, bottom: 2, left: 4 }}>
        <defs>
          <linearGradient id={gradient} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={LINE} stopOpacity={0.3} />
            <stop offset="100%" stopColor={LINE} stopOpacity={0} />
          </linearGradient>
        </defs>
        <XAxis dataKey="date" hide />
        <Tooltip
          {...TOOLTIP_PROPS}
          cursor={{ stroke: "var(--ink-border)" }}
          labelFormatter={(date) => formatShortDay(String(date))}
        />
        <Area type="monotone" dataKey={metric} name={label} stroke={LINE} strokeWidth={2} fill={`url(#${gradient})`} />
      </AreaChart>
    </ResponsiveContainer>
  )
}

export interface BarDatum {
  name: string
  count: number
}

/** Classement en barres horizontales, effectif écrit au bout de chaque barre. */
export function HorizontalBars({ data, label }: { data: BarDatum[]; label: string }) {
  return (
    <ResponsiveContainer width="100%" height={data.length * 34 + 8}>
      <BarChart data={data} layout="vertical" margin={{ top: 4, right: 32, bottom: 4, left: 0 }}>
        <XAxis type="number" hide />
        <YAxis type="category" dataKey="name" width={150} tick={TICK} tickLine={false} axisLine={false} interval={0} />
        <Tooltip {...TOOLTIP_PROPS} cursor={{ fill: "var(--ink-border)", fillOpacity: 0.4 }} />
        <Bar dataKey="count" name={label} fill={LINE} radius={[0, 4, 4, 0]} barSize={10}>
          <LabelList dataKey="count" position="right" fill="var(--ink-foreground)" fontSize={12} />
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  )
}

export interface PieDatum extends BarDatum {
  /** Couleur attachée à la catégorie, pas à son rang. */
  fill: string
}

/** Camembert et sa légende : couleur, libellé, effectif et part de chaque catégorie. */
export function PieWithLegend({ data, label }: { data: PieDatum[]; label: string }) {
  const total = data.reduce((sum, item) => sum + item.count, 0)
  return (
    <div className="flex flex-1 flex-col items-center justify-center gap-4">
      <div className="size-44" role="img" aria-label={`${label} : répartition détaillée dans la légende`}>
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Tooltip {...TOOLTIP_PROPS} />
            {/* Le contour de la couleur du panneau sépare les parts. */}
            <Pie data={data} dataKey="count" nameKey="name" outerRadius="100%" stroke="var(--ink-raised)" strokeWidth={2} />
          </PieChart>
        </ResponsiveContainer>
      </div>
      <ul className="flex w-full flex-col gap-2 text-sm">
        {data.map((item) => (
          <li key={item.name} className="flex items-center gap-2">
            <span className="size-3 shrink-0 rounded-sm" style={{ background: item.fill }} aria-hidden />
            <span className="min-w-0 flex-1 truncate">{item.name}</span>
            <span className="shrink-0 text-ink-muted tabular-nums">
              <span className="font-medium text-ink-foreground">{item.count}</span> · {formatPercent(ratio(item.count, total))}
            </span>
          </li>
        ))}
      </ul>
    </div>
  )
}

/** Répartition des notes de 1 à 5. */
export function RatingBars({ data }: { data: BarDatum[] }) {
  return (
    <ResponsiveContainer width="100%" height={132}>
      <BarChart data={data} margin={{ top: 18, right: 0, bottom: 0, left: 0 }}>
        <XAxis dataKey="name" tick={TICK} tickLine={false} axisLine={{ stroke: "var(--ink-border)" }} />
        <Tooltip {...TOOLTIP_PROPS} cursor={{ fill: "var(--ink-border)", fillOpacity: 0.4 }} />
        <Bar dataKey="count" name="Avis" fill={LINE} radius={[4, 4, 0, 0]} barSize={22}>
          <LabelList dataKey="count" position="top" fill="var(--ink-foreground)" fontSize={12} />
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  )
}

/** Jauge circulaire d'une part (0 à 1), la valeur écrite au centre. */
export function Gauge({ value, text }: { value: number; text: string }) {
  return (
    <div className="relative size-36 shrink-0">
      <ResponsiveContainer width="100%" height="100%">
        <RadialBarChart data={[{ value: value * 100 }]} innerRadius="80%" outerRadius="100%" startAngle={225} endAngle={-45}>
          <PolarAngleAxis type="number" domain={[0, 100]} tick={false} />
          <RadialBar dataKey="value" fill={LINE} cornerRadius={8} background={{ fill: "var(--ink-border)" }} />
        </RadialBarChart>
      </ResponsiveContainer>
      <p className="absolute inset-0 flex items-center justify-center text-2xl font-semibold">{text}</p>
    </div>
  )
}

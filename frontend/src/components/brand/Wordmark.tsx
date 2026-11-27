import { cn } from "cn"

/**
 * Logotype Tsenako : le mot en Urbanist gras, et un carré jaune citron
 * qui reprend l'accent de marque (étal de marché vu du dessus).
 */
export function Wordmark({ className }: { className?: string }) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-2 font-heading text-[1.35rem] leading-none font-bold tracking-[-0.03em]",
        className,
      )}
    >
      <svg aria-hidden viewBox="0 0 20 20" className="size-[0.95em] shrink-0">
        <rect x="1" y="1" width="18" height="18" rx="4" fill="var(--accent)" />
        <path d="M5 8.5h10M5 12h10" stroke="var(--ink)" strokeWidth="2" strokeLinecap="round" />
      </svg>
      Tsenako
    </span>
  )
}

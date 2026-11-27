import { type RefObject, useEffect, useRef, useState } from "react"

/** Passe à true (une seule fois) quand l'élément entre dans la fenêtre. */
export function useInView<T extends Element>(
  threshold = 0.35,
): [RefObject<T | null>, boolean] {
  const ref = useRef<T>(null)
  // Sans IntersectionObserver (vieux navigateur, tests), on considère l'élément visible.
  const [inView, setInView] = useState(() => typeof IntersectionObserver === "undefined")

  useEffect(() => {
    const node = ref.current
    if (!node || inView) return
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          setInView(true)
          observer.disconnect()
        }
      },
      { threshold },
    )
    observer.observe(node)
    return () => observer.disconnect()
  }, [inView, threshold])

  return [ref, inView]
}

/** Section actuellement à l'écran parmi une liste d'ids (pour la navbar). */
export function useActiveSection(ids: string[]): string | null {
  const [active, setActive] = useState<string | null>(ids[0] ?? null)
  const key = ids.join("|")

  useEffect(() => {
    if (typeof IntersectionObserver === "undefined") return
    const observer = new IntersectionObserver(
      (entries) => {
        const visible = entries.filter((entry) => entry.isIntersecting)
        if (visible.length > 0) setActive(visible[0].target.id)
      },
      // Bande horizontale au tiers haut de l'écran.
      { rootMargin: "-30% 0px -60% 0px" },
    )
    for (const id of key.split("|")) {
      const node = document.getElementById(id)
      if (node) observer.observe(node)
    }
    return () => observer.disconnect()
  }, [key])

  return active
}

export function usePrefersReducedMotion(): boolean {
  const [reduced] = useState(
    () =>
      typeof window !== "undefined" &&
      typeof window.matchMedia === "function" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches,
  )
  return reduced
}

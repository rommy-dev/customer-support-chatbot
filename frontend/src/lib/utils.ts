export { cn } from "cn"

/** Initiales affichées dans les avatars : « Jean Paul Rakoto » → « JR ». */
export function initials(name: string): string {
  const parts = name.trim().split(/\s+/)
  const last = parts.length > 1 ? parts.at(-1)?.[0] : ""
  return ((parts[0]?.[0] ?? "") + (last ?? "")).toUpperCase()
}

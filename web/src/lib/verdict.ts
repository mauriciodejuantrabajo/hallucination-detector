// Presentación compartida de veredictos: traduce el veredicto global y la etiqueta
// de cada claim a colores/clases coherentes, usadas por la barra de score, las
// tarjetas de claim y el historial. Centralizado para que el tema sea consistente.
import { CheckCircle2, XCircle, HelpCircle, type LucideIcon } from "lucide-react"

import type { ClaimLabel } from "./api"

// Color del score global según el veredicto del backend.
export function verdictColor(verdict: string): string {
  switch (verdict) {
    case "fiable":
      return "text-emerald-400"
    case "mayormente fiable":
      return "text-lime-400"
    case "dudosa":
      return "text-amber-400"
    case "alta alucinación":
      return "text-red-400"
    default:
      return "text-foreground"
  }
}

// Badge del veredicto con fondo de color (no solo texto).
export function verdictBadge(verdict: string): string {
  switch (verdict) {
    case "fiable":
      return "bg-emerald-500/15 text-emerald-300 ring-1 ring-emerald-500/30"
    case "mayormente fiable":
      return "bg-lime-500/15 text-lime-300 ring-1 ring-lime-500/30"
    case "dudosa":
      return "bg-amber-500/15 text-amber-300 ring-1 ring-amber-500/30"
    case "alta alucinación":
      return "bg-red-500/15 text-red-300 ring-1 ring-red-500/30"
    default:
      return "bg-muted text-foreground"
  }
}

// Color de la barra de score (un score alto = más alucinación = más rojo).
export function scoreBarColor(score: number): string {
  if (score === 0) return "bg-emerald-500"
  if (score < 0.25) return "bg-lime-500"
  if (score < 0.5) return "bg-amber-500"
  return "bg-red-500"
}

export interface ClaimStyle {
  icon: LucideIcon
  border: string
  bg: string
  text: string
  label: string
}

export const CLAIM_STYLES: Record<ClaimLabel, ClaimStyle> = {
  supported: {
    icon: CheckCircle2,
    border: "border-l-emerald-500",
    bg: "bg-emerald-500/5",
    text: "text-emerald-400",
    label: "respaldado",
  },
  hallucinated: {
    icon: XCircle,
    border: "border-l-red-500",
    bg: "bg-red-500/5",
    text: "text-red-400",
    label: "alucinado",
  },
  unverifiable: {
    icon: HelpCircle,
    border: "border-l-amber-500",
    bg: "bg-amber-500/5",
    text: "text-amber-400",
    label: "no verificable",
  },
}

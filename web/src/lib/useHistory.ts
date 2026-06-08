// Historial de análisis, persistido en localStorage para que sobreviva a recargas.
// Guarda la respuesta auditada, la fuente, el reporte completo y la marca de tiempo,
// para poder volver a abrir un análisis anterior con un clic.
import { useCallback, useEffect, useState } from "react"
import type { Report } from "./api"

export interface HistoryEntry {
  id: string
  answer: string
  source: string
  report: Report
  at: number // epoch ms
}

const KEY = "hallucination-detector:history"
const MAX_ENTRIES = 25

function load(): HistoryEntry[] {
  try {
    const raw = localStorage.getItem(KEY)
    return raw ? (JSON.parse(raw) as HistoryEntry[]) : []
  } catch {
    return []
  }
}

export function useHistory() {
  const [entries, setEntries] = useState<HistoryEntry[]>(load)

  useEffect(() => {
    try {
      localStorage.setItem(KEY, JSON.stringify(entries))
    } catch {
      // Si localStorage no está disponible, el historial vive solo en memoria.
    }
  }, [entries])

  const add = useCallback((answer: string, source: string, report: Report): string => {
    const entry: HistoryEntry = {
      id: `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
      answer,
      source,
      report,
      at: Date.now(),
    }
    setEntries((prev) => [entry, ...prev].slice(0, MAX_ENTRIES))
    return entry.id
  }, [])

  const remove = useCallback((id: string) => {
    setEntries((prev) => prev.filter((e) => e.id !== id))
  }, [])

  const clear = useCallback(() => setEntries([]), [])

  return { entries, add, remove, clear }
}
